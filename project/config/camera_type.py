OLD_CAMERA = {
    "rtsp_url": "rtsp://{ip}:554/Streaming/channels/0",
    "nuc_url": "http://{ip}/cgi-bin/httpapi/thermal.cgi?svc=sysNuc&action=exec",
    "focus_start_url": "http://{ip}/cgi-bin/httpapi/ptz.cgi?svc=focus&action=play&nearfar={direction}",
    "focus_stop_url": "http://{ip}/cgi-bin/httpapi/ptz.cgi?svc=focus&action=stop",
    "zoom_start_url": "http://{ip}/cgi-bin/httpapi/ptz.cgi?svc=continuous&action=play&zoom={direction}",
    "zoom_stop_url": "http://{ip}/cgi-bin/httpapi/ptz.cgi?svc=continuous&action=stop&zoom=true"
}

NEW_CAMERA = {
    "rtsp_url": "rtsp://{ip}:554/stream1",
    "nuc_url": "http://{ip}/cgi-bin/control/camthermalfunc.cgi?id={user_id}&passwd={password}&action=setthermalfunc&run_nuc=on",
        "focus_start_url": "http://{ip}/cgi-bin/control/zf_control.cgi?id={user_id}&passwd={password}&action=setzfmove&focus={direction}&focusspeed={focusspeed}",
    "focus_stop_url": "http://{ip}/cgi-bin/control/zf_control.cgi?id={user_id}&passwd={password}&action=setzfmove&focus=stop",
    "zoom_start_url": "http://{ip}/cgi-bin/control/zf_control.cgi?id={user_id}&passwd={password}&action=setzfmove&zoom={direction}&zoomspeed={zoomspeed}",
    "zoom_stop_url": "http://{ip}/cgi-bin/control/zf_control.cgi?id={user_id}&passwd={password}&action=setzfmove&zoom=stop"
}


