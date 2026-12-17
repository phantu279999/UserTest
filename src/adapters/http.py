"""HTTP transport with explicit timeouts and no automatic transaction retries."""
import json
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class HttpAdapter:
    def send(self, step, timeout):
        headers = dict(step.get('headers', {}))
        body = None
        if 'json' in step:
            body = json.dumps(step['json']).encode('utf-8')
            headers.setdefault('Content-Type', 'application/json')
        request = Request(step['url'], data=body, headers=headers, method=step.get('method', 'GET').upper())
        try:
            response = build_opener(NoRedirect()).open(request, timeout=timeout)
        except HTTPError as error:
            response = error
        with response:
            text = response.read().decode('utf-8', errors='replace')
            try:
                payload = json.loads(text)
            except ValueError:
                payload = None
            return {'status': response.code, 'body': payload, 'text': text}
