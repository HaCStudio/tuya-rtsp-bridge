# Tuya RTSP Bridge (HaCStudio) — Home Assistant add-on

Turn Tuya / Smart Life cameras into plain RTSP for Frigate, go2rtc, Agent DVR.

Maintained by [HaCStudio](https://github.com/HaCStudio/tuya-rtsp-bridge), based on the [original Tuya RTSP Bridge](https://github.com/DanEng1982/tuya-rtsp-bridge) by DanEng1982.

## Install (Add-on store)

1. **Settings → Add-ons → Add-on store → ⋮ → Repositories**
2. Add `https://github.com/HaCStudio/tuya-rtsp-bridge`
3. **⋮ → Check for updates**
4. Install **Tuya RTSP Bridge (HaCStudio)** → **Start**
5. Click **Open Web UI** in Home Assistant → **Create QR** → scan & confirm in Smart Life
6. Frigate / go2rtc:
   ```
   rtsp://<ha-host>:8554/<CameraName>/hd
   ```

## Security

- The web UI and management API are available through authenticated Home Assistant Ingress only. Direct requests to port 8787 are rejected; use **Open Web UI** or the sidebar.
- The RTSP endpoint on port 8554 is unchanged and does not require authentication. Use a trusted LAN or firewall rules; never forward this port to the internet.
- Home Assistant's default AppArmor protection remains enabled. Host networking is retained for camera connectivity.

## Requirements

- **host_network: true** (already set) — cameras need LAN WebRTC/UDP and PTZ TCP 6668
- Do **not** also enable the official Tuya cloud integration for the same cams (it steals the live session)

## Empty camera list after sign-in

**Restart is not enough.** On the add-on page: **Stop → Rebuild** (or Uninstall + Install). Version must be **1.2.6+**. Then Sign out → Create QR → confirm → **Refresh cameras**.

Do not paste login JSON into GitHub.

## Local copy (optional)

If you prefer a local add-on instead of the store:

```
/addons/tuya_rtsp_bridge
```

Clone the repo and symlink `homeassistant/tuya_rtsp_bridge` there, then **Check for updates**.

### Frigate PTZ controls

The bridge exposes a local ONVIF-compatible service for manual pan and tilt on
`0.0.0.0:8899`. It uses the same Tuya PTZ control as the web interface. Use
the Home Assistant host's IP address from Frigate. The service has no password
protection and can be used by anyone who can reach this port; restrict network
access to trusted clients.

Copy the Frigate YAML from the bridge UI and add each camera's
`onvif` section into its existing Frigate camera configuration. Select the
camera using its `profile` (the Tuya device ID):

```yaml
cameras:
  my_camera:
    # Keep your existing ffmpeg configuration here.
    onvif:
      host: YOUR_HOME_ASSISTANT_IP
      port: 8899
      user: frigate
      password: frigate
      profile: "YOUR_TUYA_DEVICE_ID"
```

The username and password are required by Frigate's ONVIF client but are not
verified by the bridge; they do not provide access control.

Frigate must support the `onvif.profile` setting. Restart Frigate after saving.
Use the existing RTSP URL for video; this service only adds PTZ control. Manual
pan and tilt are supported, with movement automatically stopped after two
seconds. Presets, zoom and Frigate autotracking are not supported.
