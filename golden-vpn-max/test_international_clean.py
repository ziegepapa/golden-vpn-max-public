"""Presentation regression tests for installer, Doctor and unchanged contracts."""
import contextlib, io, os, re, sys, time, unittest
from pathlib import Path
from unittest.mock import patch
import installer

class InternationalClean(unittest.TestCase):
 def test_default_and_selected_installer_language(self):
  labels={'en':'Choose a number: ','vi':'Chọn số: ','de':'Nummer wählen: '}
  for language in ('en','vi','de'):
   with self.subTest(language=language),patch.dict(os.environ,GOLDEN_LANGUAGE=language),contextlib.redirect_stdout(io.StringIO()) as out:
    record=[]
    self.assertEqual(installer.menu('Test',{'1':'OK'},ask=lambda prompt:record.append(prompt) or '1'),'1')
    self.assertEqual(record,[labels[language]])
    installer.firewall_help()
    text=out.getvalue()
    for value in ('TCP 22','51820','53','8888','Oracle','Hetzner','DigitalOcean','Vultr'):
     self.assertIn(value,text)
    if language=='en':self.assertNotRegex(text,r'[ăâđêôơưĂÂĐÊÔƠƯ\u1ea0-\u1ef9]')
 def test_unset_language_defaults_to_english(self):
  with patch.dict(os.environ,clear=True):self.assertEqual(installer.L('vi','en','de'),'en')
 def test_doctor_checks_preserve_protocol_and_count(self):
  root=Path(__file__).parent/'ops/opt/golden-ops-v1'
  # Avoid polluting imports for other legacy test modules.
  import importlib.util
  spec=importlib.util.spec_from_file_location('public_doctor_i18n_test',root/'report.py')
  report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report)
  now=int(time.time());d={'schema':1,'observed':now,'sample':now,'status':'PASS','backup':'PASS','peers':2,'online':2,'unmanaged':0,'checks':[{'name':k,'status':'PASS'} for k in report.LABELS if k in report.MANDATORY],'issue':''}
  activity={'ok':True,'activity':{'sample_time':now,'window':60,'configured':2,'recent':2,'unknown':0,'handshake_peers':2,'handshake_5m':2}}
  self.assertEqual(len(d['checks']),18)
  for language in ('en','vi','de'):
   with patch.dict(os.environ,GOLDEN_LANGUAGE=language):
    text=report.format_cli_report(d,activity,'doctor',now)
    self.assertEqual(sum(row.startswith('• ') for row in text.splitlines()),18)
    self.assertEqual(report.validate(d,now),d)
    if language=='en':self.assertNotRegex(text,r'[ăâđêôơưĂÂĐÊÔƠƯ\u1ea0-\u1ef9]')
