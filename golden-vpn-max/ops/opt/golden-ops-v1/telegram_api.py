"""Fixed Telegram API origin and methods; no redirects/proxy or credential logging."""
import json,re,urllib.request,urllib.error
TOKEN=re.compile(r'[0-9]{5,20}:[A-Za-z0-9_-]{30,100}\Z')
METHODS={'getMe','getWebhookInfo','getChat','getUpdates','sendMessage','editMessageText','answerCallbackQuery'}
class Refused(Exception):pass
class MissingMessage(Refused):pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):return None
def valid_config(c):
 return type(c)==dict and set(c)=={'token','chat','alerts'} and type(c['alerts'])==bool and type(c['token'])==str and TOKEN.fullmatch(c['token']) and type(c['chat'])==int and 0<c['chat']<2**53
def call(c,method,body=None):
 if not valid_config(c) or method not in METHODS:raise Refused('Cấu hình hoặc thao tác không được phép.')
 try:
  opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
  req=urllib.request.Request('https://api.telegram.org/bot'+c['token']+'/'+method,data=json.dumps(body or {}).encode(),headers={'Content-Type':'application/json'})
  with opener.open(req,timeout=35 if method=='getUpdates' else 12) as r:
   b=r.read(1024*1024+1)
   if len(b)>1024*1024:raise ValueError
   d=json.loads(b)
  if d.get('ok') is not True:raise ValueError
  return d['result']
 except urllib.error.HTTPError as e:
  if method=='editMessageText' and e.code==400:
   try:description=json.loads(e.read(4096)).get('description','')
   except Exception:description=''
   if description in ('Bad Request: message to edit not found',"Bad Request: message can't be edited"):
    raise MissingMessage('Không thể chỉnh tin cũ.') from None
  raise Refused('Không xác nhận được phản hồi Telegram.') from None
 except Exception:raise Refused('Không xác nhận được phản hồi Telegram.') from None
