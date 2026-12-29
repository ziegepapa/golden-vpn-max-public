"""Test actual Telegram render and API boundary without an external service or real secrets."""
import json, os, subprocess, sys, unittest
from pathlib import Path

class TelegramInternational(unittest.TestCase):
 def test_locale_and_real_api_boundary(self):
  root=Path(__file__).parent/'ops/opt/golden-ops-v1'
  script=r"""
import ast, io, json, time
from pathlib import Path
from unittest.mock import patch
import telegram_locale as l, telegram_view as v, telegram_ui as u, telegram_monitor as m, telegram_reports as r
import telegram_api as api, telegram_bot as bot
def english(text):
 assert not any(ord(c)>127 and c.isalpha() for c in text), text
now=int(time.time()); boot='fixture'; d=v.blank(); mon=m.new_state()
d.update(observed=now,boot=boot,agent_sample=now,extra_sample=now,checks=dict.fromkeys(v.ITEMS,'PASS'),dashboard_mode='WG_ONLY',
 clients=dict(home=dict(configured=1,active=1,recent=1,latest=now),full=dict(configured=1,active=1,recent=1,latest=now),unmanaged=0,unmanaged_recent=0,exposed=0,expired=0,sample_time=now),
 resources=dict(cpu_pct=12,cpu_count=2,load=[.2,.3,.4],ram_total=950,ram_available=600,swap_total=0,swap_used=0,disk_total=40000,disk_free=35000),
 backup=dict(archive_time=now,integrity='PASS',manifest=True,job_time=now,job='PASS',next_time=now+86400))
assert v.validate(d,now,boot)['observed']==now
for snap in (v.blank(),d,{**d,'checks':{**d['checks'],'fw':'FAIL','wg':'FAIL'}}):
 for mode in ('menu','status','doctor','clients','resources','backup','security','settings','dashboard','help','reports','dns','network'):
  for raw in (v.render(snap,mode,now,boot,mon),u.compact(snap,mode,now,boot,mon)[0]):
   english(l.localize_text(raw,'en'))
   assert l.localize_text(raw,'vi')==raw
 english(l.localize_text(u.doctor_detail(snap,now,boot,mon),'en'))
s=r.initial(1);s['enabled']['monthly']=True
assert r.observe(s,d,mon,now,boot)
english(l.localize_text(r.monthly_text(s,r.local(now).strftime('%Y-%m')),'en'))
for label,action in u.NAV_TEXT.items():
 assert u.NAV_TEXT.get(l.localize_text(label,'en'))==action
 assert u.NAV_TEXT.get(l.localize_text(label,'de'))==action
owner=42
for lang in ('en','de','vi'):
 text=l.localize_text('🏠 Tổng quan',lang)
 msg={'from':{'id':owner,'is_bot':False},'chat':{'id':owner,'type':'private'},'date':now,'text':text}
 assert bot.authorized({'update_id':123,'message':msg},owner,now)=='status'
 assert bot.authorized({'update_id':123,'message':{**msg,'from':{'id':43,'is_bot':False}}},owner,now) is None
payload={'chat_id':42,'text':'Tổng quan\n<pre>Đạt</pre>','reply_markup':{'inline_keyboard':[[{'text':'Tổng quan','callback_data':'Đạt'},{'text':'Đạt','copy_text':{'text':'Đạt'}},{'text':'Đạt','url':'https://example.invalid/'}]]}}
class Opener:
 def open(self,req,timeout):
  data=json.loads(req.data); assert data['text']=='Overview\n<pre>Đạt</pre>'
  a,b,c=data['reply_markup']['inline_keyboard'][0]
  assert a=={'text':'Overview','callback_data':'Đạt'} and b['copy_text']=={'text':'Đạt'} and c['url']=='https://example.invalid/'
  return io.BytesIO(b'{"ok":true,"result":{}}')
with patch.object(l,'read',side_effect=FileNotFoundError):assert l.selected_language()=='en'
for raw,lang in ((b'en\n','en'),(b'de\n','de'),(b'vi\n','vi'),(b'arbitrary','en')):
 with patch.object(l,'read',return_value=raw):assert l.selected_language()==lang
with patch.object(api,'selected_language',return_value='en'),patch.object(api,'valid_config',return_value=True),patch.object(api.urllib.request,'build_opener',return_value=Opener()):
 api.call({'token':'fixture'},'sendMessage',payload)
assert payload['text']=='Tổng quan\n<pre>Đạt</pre>'
assert l.localize_body('getUpdates',payload,'en') is payload
"""
  proc=subprocess.run([sys.executable,'-IB','-c',"import sys;sys.path.insert(0,"+repr(str(root.resolve()))+");"+script],capture_output=True,text=True)
  self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)

if __name__=='__main__':unittest.main()
