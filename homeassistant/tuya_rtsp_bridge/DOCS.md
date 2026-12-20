# Tuya RTSP Bridge (HaCStudio) — Home Assistant add-on

Turns Smart Life / Tuya cameras into RTSP for Frigate, go2rtc, Agent DVR.

Maintained by [HaCStudio](https://github.com/HaCStudio/tuya-rtsp-bridge), based on the [original Tuya RTSP Bridge](https://github.com/DanEng1982/tuya-rtsp-bridge) by DanEng1982.

## Install

1. **Settings → Add-ons → Add-on store → ⋮ → Repositories**
2. Add: `https://github.com/HaCStudio/tuya-rtsp-bridge`
3. **Check for updates**
4. Install **Tuya RTSP Bridge (HaCStudio)** → **Start**
5. Click **Open Web UI** in Home Assistant → **Create QR** → scan and confirm in Smart Life

RTSP URL:

```
rtsp://HOME-IP:8554/Camera_Name/hd
```

## Update (empty camera list)

**Restart is not enough.** On the add-on page:

1. **Stop**
2. **Rebuild** (or Uninstall + Install)
3. Version must be **1.2.6** or newer
4. **Start** → Sign out → Create QR → confirm → **Refresh cameras**

Do not paste login JSON into GitHub issues.

## Security

The management UI/API is accessible through authenticated Home Assistant Ingress only. Direct access to port 8787 is blocked. RTSP remains unauthenticated on port 8554; restrict it to trusted networks and do not expose it to the internet.

## Notes

- Needs `host_network` (already on) for camera video on the LAN
- Do not also run the official Tuya cloud integration on the same cameras
