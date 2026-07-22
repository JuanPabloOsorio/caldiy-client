import logging
import sys
import aiohttp
from aiohttp import ClientSession, TraceConfig, TraceRequestStartParams
from aiohttp_retry import RetryClient, ExponentialRetry
import asyncio
from caldiy_client.logger.logger import logger
from types import SimpleNamespace

class HttpHandler:
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url
        self.api_key = api_key
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        self._session = aiohttp.ClientSession()
        self.trace_config = TraceConfig()
        self.trace_config.on_request_start.append(self.on_request_start) # type: ignore

    async def post(self, url: str, json: dict,
                   headers: dict = {},
                   timeout: int = 30,
                   retry: int = 3,
                   backoff: int = 3) -> aiohttp.ClientResponse:

        retry_options = ExponentialRetry(
            attempts=retry,
            start_timeout=backoff,
            max_timeout=timeout,
            exceptions={aiohttp.ClientError, asyncio.TimeoutError}
        )

        retry_client = RetryClient(
            client_session=self._session, retry_options=retry_options, race_configs=[self.trace_config])

        response = await retry_client.post(
            url,
            json=json,
            headers={**self.headers, **headers},
        )
        return response

    async def get(self, url: str,
                  headers: dict = {},
                  timeout: int = 30,
                  retry: int = 3,
                  backoff: int = 3) -> aiohttp.ClientResponse:

        retry_options = ExponentialRetry(
            attempts=retry,
            start_timeout=backoff,
            max_timeout=timeout,
            exceptions={aiohttp.ClientError, asyncio.TimeoutError}
        )

        retry_client = RetryClient(
            client_session=self._session, retry_options=retry_options, race_configs=[self.trace_config])
        response = await retry_client.get(
            url,
            headers={**self.headers, **headers},
        )
        return response


    async def put(self, url: str, json: dict,
                  headers: dict = {},
                  timeout: int = 30,
                  retry: int = 3,
                  backoff: int = 3) -> aiohttp.ClientResponse:

        retry_options = ExponentialRetry(
            attempts=retry,
            start_timeout=backoff,
            max_timeout=timeout,
            exceptions={aiohttp.ClientError, asyncio.TimeoutError}
        )

        retry_client = RetryClient(
            client_session=self._session, retry_options=retry_options, race_configs=[self.trace_config])
        response = await retry_client.put(
            url,
            json=json,
            headers={**self.headers, **headers},
        )
        return response

    async def patch(self, url: str, json: dict,
                    headers: dict = {},
                    timeout: int = 30,
                    retry: int = 3,
                    backoff: int = 3) -> aiohttp.ClientResponse:

        retry_options = ExponentialRetry(
            attempts=retry,
            start_timeout=backoff,
            max_timeout=timeout,
            exceptions={aiohttp.ClientError, asyncio.TimeoutError}
        )

        retry_client = RetryClient(client_session=self._session, retry_options=retry_options, race_configs=[self.trace_config])
        response = await retry_client.patch(
            url,
            json=json,
            headers={**self.headers, **headers},
        )
        return response


    async def delete(self, url: str,
                     headers: dict = {},
                     timeout: int = 30,
                     retry: int = 3,
                     backoff: int = 3) -> aiohttp.ClientResponse:

        retry_options = ExponentialRetry(
            attempts=retry,
            start_timeout=backoff,
            max_timeout=timeout,
            exceptions={aiohttp.ClientError, asyncio.TimeoutError}
        )

        retry_client = RetryClient(
            client_session=self._session, retry_options=retry_options, race_configs=[self.trace_config])
        response = await retry_client.delete(
            url,
            headers={**self.headers, **headers},
        )
        return response


    async def close(self):
        await self._session.close()


    async def on_request_start(
        session: ClientSession, # type: ignore
        trace_config_ctx: SimpleNamespace,
        params: aiohttp.TraceRequestStartParams,
        retry_options: ExponentialRetry
    ) -> None:
        current_attempt = trace_config_ctx.trace_request_ctx['current_attempt']
        if retry_options.attempts <= current_attempt:
            logger.warning('last attempt')
