"""Bounded local JSON requests and browser policy; not public-server authentication."""
import base64
import hashlib
import re
from starlette.responses import JSONResponse

MAX_BODY_BYTES=16*1024

class MovementBodyLimit:
    def __init__(self,app):
        self.app=app
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http" or scope.get("path")!="/v1/movement" or scope.get("method")!="POST":
            return await self.app(scope,receive,send)
        async def reject(code,detail):
            await JSONResponse({"detail":detail},status_code=code,headers={"Cache-Control":"no-store"})(scope,receive,send)
        headers=scope.get("headers",[])
        lengths=[v for k,v in headers if k==b"content-length"]
        types=[v for k,v in headers if k==b"content-type"]
        if len(lengths)>1 or (lengths and not re.fullmatch(rb"[0-9]{1,20}",lengths[0])):
            return await reject(400,"invalid content length")
        if lengths and int(lengths[0])>MAX_BODY_BYTES:
            return await reject(413,"request too large")
        if len(types)!=1 or types[0].split(b";",1)[0].strip().lower()!=b"application/json":
            return await reject(415,"application/json required")
        body=bytearray()
        while True:
            message=await receive()
            if message["type"]=="http.disconnect":
                return
            if message["type"]!="http.request":
                return await reject(400,"invalid request")
            chunk=message.get("body",b"")
            if len(body)+len(chunk)>MAX_BODY_BYTES:
                return await reject(413,"request too large")
            body.extend(chunk)
            if not message.get("more_body",False):
                break
        if lengths and int(lengths[0])!=len(body):
            return await reject(400,"content length mismatch")
        sent=False
        async def replay_receive():
            nonlocal sent
            if not sent:
                sent=True
                return {"type":"http.request","body":bytes(body),"more_body":False}
            return await receive()
        await self.app(scope,replay_receive,send)

def page_policy(page):
    def hashes(tag):
        blocks=re.findall(r"<"+tag+r">(.*?)</"+tag+r">",page,flags=re.S)
        return " ".join("'sha256-"+base64.b64encode(hashlib.sha256(b.encode("utf-8")).digest()).decode()+"'" for b in blocks) or "'none'"
    return ("default-src 'none'; script-src "+hashes("script")+"; style-src "+hashes("style")+
            "; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
