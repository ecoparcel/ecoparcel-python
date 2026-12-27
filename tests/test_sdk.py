"""Replay the shared fixtures through the public methods, offline."""

import base64
import io
import json
import os
import runpy
import sys
import threading
import unittest
from collections.abc import Callable
from contextlib import chdir, redirect_stderr, redirect_stdout
from dataclasses import asdict
from http.server import HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from unittest.mock import patch
from urllib.parse import parse_qsl

import ecoparcel
import httpx
from ecoparcel import Ecoparcel, paginate, verify_webhook

CONTRACT: Path = Path(__file__).resolve().parents[1] / 'contract'
KEY: str = 'ecp_test_fixture'
EXAMPLES: Path = Path(__file__).resolve().parents[1] / 'examples'


def read(name: str) -> Any:
    return json.loads((CONTRACT / name).read_text(encoding='utf-8'))


def make_response(response: dict[str, Any]) -> httpx.Response:
    """A fixture's answer as HTTP."""
    if 'file' in response:
        return httpx.Response(response['status'], headers=response['headers'], content=base64.b64decode(response['file']))
    return httpx.Response(response['status'], headers=response.get('headers'), json=response['body'] if 'body' in response else None)


def success(name: str, **changes: Any) -> httpx.Response:
    """The first answer of a fixture, with some fields of its body changed."""
    response = read(f'cases/{name}.json')['responses'][0]
    return make_response(response | ({'body': response['body'] | changes} if changes else {}))


def refused(code: str, headers: dict[str, str] | None = None, **details: Any) -> httpx.Response:
    """The error envelope of one code."""
    error = read('errors.json')[code]
    return httpx.Response(error['status'], headers=headers, json={'error': {'code': code, 'message': error['message'], 'details': details}})


def make_client(handle: Callable[[httpx.Request], httpx.Response], **options: Any) -> Ecoparcel:
    return Ecoparcel(KEY, transport=httpx.MockTransport(handle), **options)


class SdkTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sleep = self.enterContext(patch('ecoparcel.transport.time.sleep'))
        self.sent: list[httpx.Request] = []

    def answer(self, *responses: httpx.Response | Exception) -> Callable[[httpx.Request], httpx.Response]:
        """A transport that records requests and gives these answers in turn."""
        replies = iter(responses)

        def handle(request: httpx.Request) -> httpx.Response:
            self.sent.append(request)
            reply = next(replies)
            if isinstance(reply, Exception):
                raise reply
            return reply

        return handle

    def call_case(self, client: Ecoparcel, case: dict[str, Any]) -> Any:
        """Call the method a fixture is about, the way a user would."""
        request = case['request']
        named = {**case['options'], **request.get('body', {})}
        if 'idempotencyKey' in request:
            named['idempotency_key'] = request['idempotencyKey']
        return getattr(client, case['operationId'])(*case['arguments'], **named)

    def assert_request(self, sent: httpx.Request, expected: dict[str, Any]) -> None:
        """The request on the wire is the one the fixture describes."""
        path, _, query = sent.url.raw_path.decode().partition('?')
        self.assertEqual((sent.method, sent.url.host, path), (expected['method'], 'www.ecoparcel.eu', expected['path']))
        self.assertCountEqual([list(pair) for pair in parse_qsl(query)], expected['query'])
        self.assertEqual((sent.headers['Authorization'], sent.headers.get('Idempotency-Key')), (f'Bearer {KEY}', expected.get('idempotencyKey')))
        self.assertEqual(json.loads(sent.content) if sent.content else None, expected.get('body'))

    def assert_result(self, result: Any, response: dict[str, Any]) -> None:
        """The typed result holds everything the answer held."""
        if 'file' in response:
            self.assertEqual(result, base64.b64decode(response['file']))
        elif 'body' in response:
            self.assertTrue(type(result).__module__ == 'ecoparcel.models')
            self.assertEqual(asdict(result), response['body'] | response.get('absent', {}))
        else:
            self.assertIsNone(result)

    def test_shared_cases(self) -> None:
        covered = set()
        for path in sorted((CONTRACT / 'cases').glob('*.json')):
            case = json.loads(path.read_text(encoding='utf-8'))
            covered.add(case['operationId'])
            self.sent.clear()
            with self.subTest(case=path.stem), make_client(self.answer(*map(make_response, case['responses']))) as client:
                last = case['responses'][-1]
                if 'error' in case:
                    with self.assertRaises(ecoparcel.ApiError) as caught:
                        self.call_case(client, case)
                    self.assert_error(caught.exception, case['error'], last)
                else:
                    self.assert_result(self.call_case(client, case), last)
                self.assertEqual(len(self.sent), case['attempts'])
                for request in self.sent:
                    self.assert_request(request, case['request'])
        self.assertEqual(covered, read('operations.json').keys())

    def assert_error(self, error: ecoparcel.ApiError, family: str, response: dict[str, Any]) -> None:
        """Class and fields come from the envelope."""
        self.assertIs(type(error), getattr(ecoparcel, family))
        self.assertEqual(error.status, response['status'])
        body = response['body']['error']
        self.assertEqual({name: getattr(error, name) for name in body}, body)

    def test_every_error_code_raises_its_family(self) -> None:
        for code, error in read('errors.json').items():
            with self.subTest(code=code), make_client(lambda _: httpx.Response(error['status'], json={'error': {'code': code}}), retries=0) as client:  # noqa: B023
                with self.assertRaises(ecoparcel.ApiError) as caught:
                    client.get_balance()
                self.assertIs(type(caught.exception), getattr(ecoparcel, error['family']))

    def test_a_write_without_a_given_key_gets_one_and_keeps_it(self) -> None:
        timeouts = [httpx.ReadTimeout('no answer')] * 3
        with make_client(self.answer(*timeouts)) as client, self.assertRaises(ecoparcel.RequestTimeout) as caught:
            client.pay_order('K7M2QX', expected_total='12.40')
        keys = {request.headers['Idempotency-Key'] for request in self.sent}
        self.assertEqual((len(self.sent), keys), (3, {caught.exception.idempotency_key}))
        self.assertRegex(keys.pop(), r'^[0-9a-f-]{36}$')

    def test_a_timeout_of_a_write_without_a_key_is_not_repeated(self) -> None:
        with make_client(self.answer(httpx.ReadTimeout('no answer'))) as client, self.assertRaises(ecoparcel.RequestTimeout):
            client.create_webhook(url='https://shop.example.com/webhooks', events=['order.paid'])
        self.assertEqual(len(self.sent), 1)

    def test_waits_as_long_as_the_api_asks_but_never_longer_than_the_timeout(self) -> None:
        limited = {'RateLimit-Reset': '7'}
        for status, headers, timeout, waits in (
            (429, limited, 30, [7.0]),
            (429, limited, 5, []),
            (503, {'Retry-After': '4'}, 30, [4.0]),
            (502, limited, 30, None),
        ):
            with self.subTest(status=status, timeout=timeout):
                self.sleep.reset_mock()
                replies = self.answer(httpx.Response(status, headers=headers), httpx.Response(200, json={'items': []}))
                with make_client(replies, timeout=timeout) as client:
                    if waits == []:
                        with self.assertRaises(ecoparcel.RateLimitError) as caught:
                            client.list_webhooks()
                        self.assertEqual(caught.exception.retry_after, 7)
                    else:
                        client.list_webhooks()
                slept = [call.args[0] for call in self.sleep.call_args_list]
                self.assertTrue(slept == waits if waits is not None else slept[0] < 1, slept)

    def test_answers_that_are_not_the_contract(self) -> None:
        for reply, error, code in (
            (httpx.Response(200, text='<html>'), ecoparcel.InvalidResponse, None),
            (httpx.Response(200, json={'items': 5}), ecoparcel.InvalidResponse, None),
            (httpx.Response(302, headers={'Location': 'https://other.example.com/'}), ecoparcel.ApiError, 'unexpected_response'),
            (httpx.Response(403, text='<html>blocked</html>'), ecoparcel.PermissionDeniedError, 'unexpected_response'),
            (httpx.Response(403, json={'error': {'code': 1010}}), ecoparcel.PermissionDeniedError, 'unexpected_response'),
        ):
            with self.subTest(status=reply.status_code), make_client(self.answer(reply)) as client, self.assertRaises(error) as caught:
                client.list_webhooks()
            self.assertEqual(getattr(caught.exception, 'code', None), code)

    def test_unknown_fields_are_ignored(self) -> None:
        with make_client(self.answer(httpx.Response(200, json={'items': [], 'later': 1}))) as client:
            self.assertEqual(client.list_webhooks().items, [])

    def test_request_reaches_any_api_path_and_no_other(self) -> None:
        with make_client(self.answer(httpx.Response(503), httpx.Response(200, json=[1]), httpx.Response(204), httpx.Response(503))) as client:
            self.assertEqual(client.request('GET', '/api/v2/later', query={'a': 'b c', 'skip': None}), [1])
            self.assertIsNone(client.request('POST', '/api/v2/later', body={'x': None}, idempotency_key='mine'))
            with self.assertRaises(ecoparcel.ServerError):
                client.request('POST', '/api/v2/later')
            self.assertEqual([request.headers.get('Idempotency-Key') for request in self.sent], [None, None, 'mine', None])
            for path in (
                'https://other.example.com/api/x',
                '//other.example.com/api/x',
                '/other',
                '/api/../admin',
                '/api/%2e%2E/admin',
                '/api/x?a=1',
                '/api/x\n',
            ):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    client.request('GET', path)
            for order_id in ('', '.', '..'):
                with self.subTest(order_id=order_id), self.assertRaises(ValueError):
                    client.get_order(order_id)
            with self.assertRaises(ValueError):
                client.pay_order('K7M2QX', idempotency_key='')
        self.assertEqual(len(self.sent), 4)

    def test_configuration(self) -> None:
        for options in (
            {'api_key': ''},
            {'api_key': 'a b'},
            {'base_url': 'http://www.ecoparcel.eu'},
            {'base_url': 'https://user@example.com'},
            {'base_url': 'https://example.com/api'},
            {'timeout': 0},
            {'retries': 9},
        ):
            with self.subTest(options=options), self.assertRaises(ValueError):
                Ecoparcel(**options)
        with Ecoparcel(base_url='http://localhost:8000', transport=httpx.MockTransport(self.answer(httpx.Response(200, json={'items': []})))) as visitor:
            visitor.list_webhooks()
        self.assertNotIn('Authorization', self.sent[0].headers)

    def test_paginate_reads_every_page(self) -> None:
        row = read('cases/list_orders.json')['responses'][0]['body']['items'][0]
        pages = [httpx.Response(200, json={'items': [row] * size, 'count': 130}) for size in (100, 30)]
        with make_client(self.answer(*pages)) as client:
            rows = list(paginate(client.list_orders, is_paid=True))
        self.assertEqual((len(rows), rows[0].id), (130, row['id']))
        self.assertEqual([request.url.query.decode() for request in self.sent], [f'is_paid=true&limit=100&offset={offset}' for offset in (0, 100)])

    def test_webhook_vectors(self) -> None:
        shared = read('webhooks.json')
        for vector in shared['vectors']:
            with self.subTest(vector=vector['name']):
                arguments = (vector['body'].encode(), vector['headers'], shared['secret'])
                if vector['valid']:
                    event = verify_webhook(*arguments, now=shared['now'])
                    expected = json.loads(vector['body'])
                    expected['data'] |= vector.get('absent', {})
                    self.assertEqual(event if isinstance(event, dict) else asdict(event), expected)
                else:
                    with self.assertRaises(ecoparcel.WebhookVerificationError):
                        verify_webhook(*arguments, now=shared['now'])
        for secret in ('', 'whsec_', 'whsec_***'):
            with self.subTest(secret=secret), self.assertRaises(ValueError):
                verify_webhook(b'{}', {}, secret)

    def run_recipe(self, name: str, arguments: list[str], replies: list[httpx.Response]) -> str:
        """Run the file as a user does and return what it prints. Only the network is replaced."""
        self.sent.clear()
        handle = self.answer(*replies)
        with (
            patch('httpx.HTTPTransport.handle_request', lambda _, request: (request.read(), handle(request))[1]),
            patch.dict(os.environ, {'ECOPARCEL_API_KEY': KEY}),
            patch.object(sys, 'argv', [name, *arguments]),
            redirect_stdout(io.StringIO()) as printed,
        ):
            runpy.run_path(str(EXAMPLES / f'{name}.py'), run_name='__main__')
        return printed.getvalue()

    def test_recipes(self) -> None:
        create, quote = 'POST /api/v2/orders', 'POST /api/v2/quotes'
        paid, draft = {'reference': '1042', 'pay': True}, {'transportation_type': 'locker_to_locker', 'pay': None}
        chosen = {'shipper_point': '90211', 'consignee_point': '184223', 'expected_total': '12.40'}
        wrong, tracked = 'The request does not match the schema.', 'K7M2QX01 in_transit: Parcel arrived at the sorting centre\n'
        prices = 'door_to_door economy: 12.40 EUR, 2-4 working days\nlocker_to_locker: A parcel is heavier than we take.\n'
        refusals = (
            (success('create_order.validation_error'), f'parcels.0.value: {wrong}\nconsignee.postcode: {wrong}\n'),
            (refused('price_changed', total='13.10'), 'Nothing was charged. The price is now 13.10 EUR: ask before you pay it.\n'),
            (refused('payment_failed'), 'Not paid. The payment was refused. Nothing was charged.\n'),
            (refused('rate_limited', {'Retry-After': '120'}), 'Too many requests. Run this again in 120 seconds.\n'),
        )
        for name, arguments, replies, requests, printed in (
            ('quickstart', [], [success('create_order')], [(create, paid)], 'K7M2QX new 12.40 https://www.ecoparcel.eu/tracking/K7M2QX/\n'),
            ('quote', [], [success('get_quote')], [(quote, {})], prices),
            (
                'parcel_locker',
                [],
                [success('create_order.draft'), success('list_service_points'), success('pay_order.locker')],
                [(create, draft), ('GET /api/v2/service-points?order=K7M2QX', {}), ('POST /api/v2/orders/K7M2QX/pay', chosen)],
                'K7M2QX new: to Locker Invalidenstr., Invalidenstr. 50, Berlin\n',
            ),
            ('track', ['K7M2QX'], [success('get_tracking')], [('GET /api/v2/tracking/K7M2QX', {})], tracked),
            ('track', ['K7M2QX', '10115'], [success('get_tracking')], [('GET /api/v2/tracking/K7M2QX?postcode=10115', {})], tracked),
            *(('errors', [], [refusal], [(create, paid | {'expected_total': '12.40'})], explanation) for refusal, explanation in refusals),
        ):
            with self.subTest(recipe=name, printed=printed), TemporaryDirectory() as folder, chdir(folder):
                self.assertEqual(self.run_recipe(name, arguments, replies), printed)
                self.assertEqual([f'{request.method} {request.url.raw_path.decode()}' for request in self.sent], [line for line, _ in requests])
                for request, (_, fields) in zip(self.sent, requests, strict=True):
                    body = json.loads(request.content or '{}')
                    self.assertEqual({field: body.get(field) for field in fields}, fields)
                files = {path.name: path.read_bytes() for path in Path(folder).iterdir()}
                self.assertEqual(files, {'K7M2QX.pdf': b'%PDF-1.7\n'} if name == 'quickstart' else {})

    def test_webhook_recipe(self) -> None:
        """A real exchange over loopback: a genuine event is handled once, a forged one is refused."""
        shared = read('webhooks.json')
        vector = next(item for item in shared['vectors'] if item['name'] == 'label.ready')
        forged = vector['headers'] | {'webhook-signature': 'v1,AAAA'}
        endpoint = runpy.run_path(str(EXAMPLES / 'webhooks.py'))['WebhookEndpoint']
        with (
            HTTPServer(('127.0.0.1', 0), endpoint) as server,
            patch('ecoparcel.webhooks.time.time', return_value=shared['now']),
            patch.dict(os.environ, {'ECOPARCEL_WEBHOOK_SECRET': shared['secret']}),
            redirect_stdout(io.StringIO()) as printed,
            redirect_stderr(io.StringIO()),
        ):
            threading.Thread(target=server.serve_forever, daemon=True).start()
            address = f'http://127.0.0.1:{server.server_port}'
            statuses = [
                httpx.post(address, content=vector['body'].encode(), headers=headers, trust_env=False).status_code
                for headers in (vector['headers'], vector['headers'], forged)
            ]
            server.shutdown()
        self.assertEqual((statuses, printed.getvalue()), ([200, 200, 400], 'K7M2QX: the label can be downloaded\n'))


if __name__ == '__main__':
    unittest.main()
