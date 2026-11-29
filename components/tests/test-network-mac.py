import ast,subprocess,unittest
from pathlib import Path
from unittest.mock import Mock

source=Path(__file__).parents[1]/'shadow_network_tools.py'
tree=ast.parse(source.read_text())
nodes=[n for n in tree.body if (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in {'MAC_FIELDS','MAC_LABELS'} for t in n.targets)) or (isinstance(n,ast.FunctionDef) and n.name in {'read_mac','change_mac'})]

class MACSettings(unittest.TestCase):
 def setUp(self):
  self.calls=[];self.env={'subprocess':subprocess,'nm':Mock(return_value=''),'active_profile':lambda _:'test-uuid'}
  exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),'exec'),self.env)
 def test_actual_networkmanager_device_names(self):
  for kind,field in [('ethernet','802-3-ethernet.cloned-mac-address'),('wifi','802-11-wireless.cloned-mac-address')]:
   self.assertEqual(self.env['read_mac']('uuid',kind),'preserve')
   self.env['nm'].assert_called_with('--escape','no','-g',field,'connection','show','uuid')
 def test_custom_value_is_not_reported_as_hardware_default(self):
  self.env['nm'].return_value='02:11:22:33:44:55'
  self.assertEqual(self.env['read_mac']('uuid','ethernet'),'02:11:22:33:44:55')
 def test_saving_does_not_restart_the_active_connection(self):
  def nm(*args):
   self.calls.append(args)
   if args[:2]==('-g','GENERAL.TYPE'):return 'ethernet'
   if args[:4]==('--escape','no','-g','802-3-ethernet.cloned-mac-address'):return '02:11:22:33:44:55'
   return ''
  self.env['nm']=nm
  self.assertIn('Reconnect',self.env['change_mac']('eth0','random'))
  self.assertIn(('connection','modify','uuid','test-uuid','802-3-ethernet.cloned-mac-address','random'),self.calls)
  self.assertFalse(any(c[:2] in [('device','reapply'),('connection','down'),('connection','up')] for c in self.calls))

if __name__=='__main__':unittest.main()
