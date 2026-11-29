import runpy,unittest
from pathlib import Path
module=runpy.run_path(str(Path(__file__).parents[1]/'security/shadowrealm-os-firewall-summary'))
def match(protocol,field,value):return {'match':{'op':'==','left':{'payload':{'protocol':protocol,'field':field}},'right':value}}
def rule(*expressions,chain='input'):return {'rule':{'chain':chain,'expr':[*expressions,{'accept':None}]}}
class FirewallSummary(unittest.TestCase):
 def test_active_ports_sets_ranges_dhcp_and_restrictions(self):
  data={'nftables':[
   rule(match('tcp','dport',22)),
   rule(match('tcp','dport',{'set':[80,443]})),
   rule(match('udp','dport',{'range':[6000,6010]})),
   rule(match('udp','sport',67),match('udp','dport',68)),
   rule(match('udp','sport',547),match('udp','dport',546)),
   rule(match('tcp','dport',2222),{'match':{'op':'==','left':{'payload':{'protocol':'ip','field':'saddr'}},'right':'10.0.2.2'}}),
   rule(match('tcp','dport',9999),chain='forward')]}
  text,restricted,partial=module['summarize'](data)
  self.assertEqual(text,'22/tcp, 68/udp, 80/tcp, 443/tcp, 546/udp, 2222/tcp*, 6000-6010/udp')
  self.assertTrue(restricted);self.assertFalse(partial)
 def test_named_sets_and_unresolved_sets(self):
  data={'nftables':[{'set':{'name':'ports','elem':[53,443]}},rule(match('udp','dport','@ports')),rule(match('tcp','dport','@unknown'))]}
  text,restricted,partial=module['summarize'](data)
  self.assertEqual(text,'53/udp, 443/udp, additional rules');self.assertTrue(partial)
 def test_no_ports_and_stateful_rules(self):
  self.assertEqual(module['summarize']({'nftables':[rule({'match':{'left':{'ct':{'key':'state'}},'op':'in','right':['established','related']}})]}),('none',False,False))
if __name__=='__main__':unittest.main()
