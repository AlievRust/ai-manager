from __future__ import annotations

from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse, Response

from app.widget.templates.frame import WIDGET_FRAME_HTML


router = APIRouter(prefix="/widget", tags=["widget"])


@router.get("/frame", response_class=HTMLResponse)
async def widget_frame(
    source: str | None = Query(default=None),
    page: str | None = Query(default=None),
) -> HTMLResponse:
    # Template reads query params directly; args here for clarity.
    return HTMLResponse(WIDGET_FRAME_HTML)


@router.get("/loader.js")
async def widget_loader_js() -> Response:
    """Embeddable loader: injects a resizable iframe and listens to postMessage resize events."""
    js = r"""(function(){
  try{
    var script = document.currentScript;
    var base = (script && (script.getAttribute('data-base') || script.getAttribute('data-api-base'))) || '';
    if(!base){
      try{ base = new URL(script.src).origin; }catch(e){ base = ''; }
    }
    var source = (script && script.getAttribute('data-source')) || 'site_widget';
    var z = (script && script.getAttribute('data-z')) || '2147483646';

    var pageUrl = encodeURIComponent(window.location.href);

    var src = base + '/widget/frame?source=' + encodeURIComponent(source) + '&page=' + pageUrl;



    var iframe = document.createElement('iframe');
    iframe.src = src;
    iframe.title = 'BBK Invest Chat Widget';
    iframe.setAttribute('aria-label','BBK Invest Chat Widget');
    iframe.style.position = 'fixed';
    iframe.style.right = '16px';
    iframe.style.bottom = '16px';
    iframe.style.width = '64px';
    iframe.style.height = '64px';
    iframe.style.border = 'none';
    iframe.style.borderRadius = '16px';
    iframe.style.overflow = 'hidden';
    iframe.style.zIndex = z;
    iframe.style.background = 'transparent';
    iframe.allow = 'clipboard-write';

    document.body.appendChild(iframe);

    function clamp(n, min, max){ return Math.max(min, Math.min(max, n)); }
    function applySize(w, h){
      if(typeof w === 'string' && (w.indexOf('vw')>0 || w.indexOf('vh')>0)){
        iframe.style.width = w; iframe.style.height = h;
        iframe.style.right = '0'; iframe.style.bottom = '0';
        iframe.style.borderRadius = '0';
        return;
      }
      var vw = Math.max(document.documentElement.clientWidth || 0, window.innerWidth || 0);
      var vh = Math.max(document.documentElement.clientHeight || 0, window.innerHeight || 0);
      var ww = clamp(parseInt(w||64,10), 64, vw);
      var hh = clamp(parseInt(h||64,10), 64, vh);
      iframe.style.width = ww + 'px';
      iframe.style.height = hh + 'px';
      iframe.style.right = '16px';
      iframe.style.bottom = '16px';
      iframe.style.borderRadius = (ww<=80 && hh<=80) ? '16px' : '16px';
    }

    window.addEventListener('message', function(ev){
      var d = ev && ev.data;
      if(!d || d.type !== 'bbk_widget_resize') return;
      applySize(d.w, d.h);
    });

  }catch(e){ /* silent */ }
})();"""
    return Response(content=js, media_type="application/javascript; charset=utf-8")
