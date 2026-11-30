# -*- encoding: utf-8 -*-

try:
    from urllib2 import urlopen, Request
    from urllib import urlencode
except ImportError:
    from urllib.request import urlopen, Request
    from urllib.parse import urlencode

import hmac
from hashlib import sha256
from json import dumps


from django.conf import settings


class CentrifugoError(Exception):
    pass


def send(channel, data, **kwargs):
    if type(data) not in (set, dict, list, tuple):
        kwargs['message'] = data

    data = dumps([{
        "method": "publish",
        "params": {
            "channel": channel,
            "data": kwargs,
        },
    }])
    token = settings.CENTRIFUGO_TOKEN
    if not isinstance(token, bytes):
        token = token.encode('utf-8')
    sign = hmac.new(token, data.encode('utf-8'), sha256).hexdigest()
    payload = urlencode({'data': data, 'sign': sign}).encode('utf-8')

    response = urlopen(
        Request(settings.CENTRIFUGO_API),
        payload,
        timeout=10
    )
    if response.code != 200:
        raise CentrifugoError(response.read())
    return True
