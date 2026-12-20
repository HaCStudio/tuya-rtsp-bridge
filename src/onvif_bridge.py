"""Minimal ONVIF media and PTZ service for local Frigate instances.

The bridge intentionally advertises continuous pan/tilt only; it cannot
provide measured positions, presets, zoom or Frigate autotracking.
"""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

SOAP = 'http://www.w3.org/2003/05/soap-envelope'
DEVICE = 'http://www.onvif.org/ver10/device/wsdl'
MEDIA = 'http://www.onvif.org/ver10/media/wsdl'
PTZ = 'http://www.onvif.org/ver20/ptz/wsdl'
SCHEMA = 'http://www.onvif.org/ver10/schema'
SPACE = 'http://www.onvif.org/ver10/tptz/PanTiltSpaces/VelocityGenericSpace'


def _e(value):
    return escape(str(value), {'"': '&quot;'})


def _profiles(cameras):
    return [c for c in cameras if c.get('deviceId')]


def _profile(cam):
    token = _e(cam['deviceId'])
    name = _e(cam.get('deviceName') or cam['deviceId'])
    return f'''<trt:Profiles token="{token}" fixed="true"><tt:Name>{name}</tt:Name>
      <tt:VideoEncoderConfiguration token="encoder"><tt:Name>Video</tt:Name><tt:UseCount>1</tt:UseCount><tt:Encoding>H264</tt:Encoding><tt:Resolution><tt:Width>1920</tt:Width><tt:Height>1080</tt:Height></tt:Resolution><tt:Quality>1</tt:Quality><tt:SessionTimeout>PT60S</tt:SessionTimeout></tt:VideoEncoderConfiguration>
      <tt:PTZConfiguration token="ptz"><tt:Name>PanTilt</tt:Name><tt:UseCount>1</tt:UseCount><tt:NodeToken>node</tt:NodeToken><tt:DefaultContinuousPanTiltVelocitySpace>{SPACE}</tt:DefaultContinuousPanTiltVelocitySpace><tt:DefaultPTZTimeout>PT2S</tt:DefaultPTZTimeout></tt:PTZConfiguration></trt:Profiles>'''


def create_server(cameras, ptz, host='0.0.0.0', port=8899):
    movement_lock = threading.Lock()
    timers = {}

    def move_camera(token, direction):
        with movement_lock:
            old = timers.pop(token, None)
            if old:
                old.cancel()
            if not direction:
                ptz.stop(token)
                return
            ptz.move(token, direction)
            def timeout_stop():
                with movement_lock:
                    if timers.get(token) is timer:
                        timers.pop(token, None)
                        try:
                            ptz.stop(token)
                        except Exception:
                            pass
            timer = threading.Timer(2, timeout_stop)
            timer.daemon = True
            timers[token] = timer
            timer.start()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def do_POST(self):
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if length <= 0 or length > 65536:
                    raise ValueError('Invalid request length')
                root = ET.fromstring(self.rfile.read(length))
                body = root.find(f'{{{SOAP}}}Body')
                if body is None or len(body) != 1:
                    raise ValueError('Invalid SOAP body')
                operation = body[0]
                name = operation.tag.rsplit('}', 1)[-1]
                prefix = 'tds' if operation.tag.startswith('{' + DEVICE + '}') else 'trt' if operation.tag.startswith('{' + MEDIA + '}') else 'tptz' if operation.tag.startswith('{' + PTZ + '}') else None
                if not prefix:
                    raise ValueError('Unknown service')
                payload = self.dispatch(name, operation, prefix)
                content = f'<{prefix}:{name}Response>{payload}</{prefix}:{name}Response>'
                self.respond(200, content)
            except Exception as exc:
                self.respond(500, f'<s:Fault><s:Code><s:Value>s:Receiver</s:Value></s:Code><s:Reason><s:Text xml:lang="en">{_e(exc)}</s:Text></s:Reason></s:Fault>')

        def respond(self, code, content):
            data = (f'<?xml version="1.0" encoding="utf-8"?><s:Envelope xmlns:s="{SOAP}" xmlns:tds="{DEVICE}" xmlns:trt="{MEDIA}" xmlns:tptz="{PTZ}" xmlns:tt="{SCHEMA}"><s:Body>{content}</s:Body></s:Envelope>').encode()
            self.send_response(code)
            self.send_header('Content-Type', 'application/soap+xml; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def dispatch(self, name, operation, prefix):
            authority = self.headers.get('Host') or f'{self.connection.getsockname()[0]}:{self.server.server_port}'
            addr = f'http://{_e(authority)}/onvif'
            if name == 'GetCapabilities' and prefix == 'tds':
                return f'<tds:Capabilities><tt:Media><tt:XAddr>{addr}/media_service</tt:XAddr></tt:Media><tt:PTZ><tt:XAddr>{addr}/ptz_service</tt:XAddr></tt:PTZ></tds:Capabilities>'
            if name == 'GetServices' and prefix == 'tds':
                return ''.join(f'<tds:Service><tds:Namespace>{ns}</tds:Namespace><tds:XAddr>{addr}/{path}_service</tds:XAddr><tds:Version><tt:Major>2</tt:Major><tt:Minor>0</tt:Minor></tds:Version></tds:Service>' for ns, path in [(DEVICE, 'device'), (MEDIA, 'media'), (PTZ, 'ptz')])
            if name == 'GetProfiles' and prefix == 'trt':
                return ''.join(_profile(c) for c in _profiles(cameras()))
            if name == 'GetVideoSources' and prefix == 'trt':
                return ''.join(
                    f'<trt:VideoSources token="{_e(cam["deviceId"])}">'
                    '<tt:Framerate>15</tt:Framerate>'
                    '<tt:Resolution><tt:Width>1920</tt:Width><tt:Height>1080</tt:Height></tt:Resolution>'
                    '</trt:VideoSources>'
                    for cam in _profiles(cameras())
                )
            if name == 'GetConfigurationOptions' and prefix == 'tptz':
                return f'<tptz:PTZConfigurationOptions><tt:Spaces><tt:ContinuousPanTiltVelocitySpace><tt:URI>{SPACE}</tt:URI><tt:XRange><tt:Min>-1</tt:Min><tt:Max>1</tt:Max></tt:XRange><tt:YRange><tt:Min>-1</tt:Min><tt:Max>1</tt:Max></tt:YRange></tt:ContinuousPanTiltVelocitySpace></tt:Spaces><tt:PTZTimeout><tt:Min>PT1S</tt:Min><tt:Max>PT5S</tt:Max></tt:PTZTimeout></tptz:PTZConfigurationOptions>'
            if name == 'GetPresets' and prefix == 'tptz':
                return ''
            if name == 'GetServiceCapabilities' and prefix == 'tptz':
                return '<tptz:Capabilities MoveStatus="false" StatusPosition="false" />'
            if name in ('ContinuousMove', 'Stop') and prefix == 'tptz':
                token = operation.findtext(f'{{{PTZ}}}ProfileToken')
                if not any(c['deviceId'] == token for c in _profiles(cameras())):
                    raise ValueError('Unknown camera profile')
                if name == 'Stop':
                    move_camera(token, '')
                else:
                    velocity = operation.find(f'{{{PTZ}}}Velocity/{{{SCHEMA}}}PanTilt')
                    if velocity is None:
                        raise ValueError('PanTilt velocity required')
                    x, y = float(velocity.get('x', '0')), float(velocity.get('y', '0'))
                    direction = ('up' if y > 0 else 'down' if y < 0 else '') + ('right' if x > 0 else 'left' if x < 0 else '')
                    if direction:
                        move_camera(token, direction)
                    else:
                        move_camera(token, '')
                return ''
            raise ValueError('Unsupported ONVIF operation')

    return ThreadingHTTPServer((host, port), Handler)


def start(cameras, ptz, port=8899):
    server = create_server(cameras, ptz, port=port)
    threading.Thread(target=server.serve_forever, daemon=True, name='onvif').start()
    return server
