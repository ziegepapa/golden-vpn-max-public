#!/bin/bash
set -euo pipefail
WAN=$(cat /opt/golden-clean/wan)
[[ "$WAN" =~ ^[a-zA-Z0-9_.-]{1,15}$ ]]
CHECK=${1:-}
REVIEW=0
case "$CHECK" in
  --review) REVIEW=1; CHECK=--check ;;
  --review-extra) REVIEW=2; CHECK=--check ;;
  --check|'') ;;
  *) exit 2 ;;
esac
chain() {
  if [[ $CHECK == --check ]]; then return 0; else "$1" -w -N "$2" 2>/dev/null || "$1" -w -L "$2" -n >/dev/null; fi
}
add() { [[ $CHECK != --check ]] || return 0; local bin=$1 c=$2; shift 2; if ! "$bin" -w -C "$c" "$@" 2>/dev/null; then [[ $CHECK != --check ]] || return 1; "$bin" -w -A "$c" "$@"; fi; }
jump() { [[ $CHECK != --check ]] || return 0;
  if ! "$1" -w -C "$2" -j "$3" 2>/dev/null; then [[ $CHECK != --check ]] || return 1; "$1" -w -I "$2" 1 -j "$3"; fi
  local first; first=$("$1" -w -S "$2" | awk '$1=="-A" && !seen++ {print}')
  [[ "$first" == "-A $2 -j $3" ]]
}
for b in iptables ip6tables; do
  chain "$b" GOLDEN_CLEAN_IN
  add "$b" GOLDEN_CLEAN_IN -i lo -j RETURN
  if [[ $b == iptables ]]; then
    add "$b" GOLDEN_CLEAN_IN -i "$WAN" -p udp --dport 51820 -j ACCEPT
    for proto in tcp udp; do add "$b" GOLDEN_CLEAN_IN -i wg0 -s 10.66.66.0/24 -d 10.66.66.1 -p "$proto" --dport 53 -j ACCEPT; done
    add "$b" GOLDEN_CLEAN_IN -i wg0 -s 10.66.66.0/24 -d 10.66.66.1 -p tcp --dport 8888 -j ACCEPT
  fi
  # No public DNS, dashboard, or Pi-hole web listeners, including during install.
  add "$b" GOLDEN_CLEAN_IN -p tcp -m multiport --dports 53,80,443,5335,8080,8443,8888 -j DROP
  add "$b" GOLDEN_CLEAN_IN -p udp -m multiport --dports 53,5335 -j DROP
  add "$b" GOLDEN_CLEAN_IN -i wg0 -j DROP
  jump "$b" INPUT GOLDEN_CLEAN_IN
  chain "$b" GOLDEN_CLEAN_FWD
  if [[ $b == iptables ]]; then
    add "$b" GOLDEN_CLEAN_FWD -i wg0 -o "$WAN" -s 10.66.66.0/24 -d 10.0.0.0/8 -j DROP
    add "$b" GOLDEN_CLEAN_FWD -i wg0 -o "$WAN" -s 10.66.66.0/24 -d 172.16.0.0/12 -j DROP
    add "$b" GOLDEN_CLEAN_FWD -i wg0 -o "$WAN" -s 10.66.66.0/24 -d 192.168.0.0/16 -j DROP
    add "$b" GOLDEN_CLEAN_FWD -i wg0 -d 169.254.0.0/16 -j DROP
    add "$b" GOLDEN_CLEAN_FWD -i wg0 -o "$WAN" -s 10.66.66.0/24 -j ACCEPT
    add "$b" GOLDEN_CLEAN_FWD -i "$WAN" -o wg0 -d 10.66.66.0/24 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
  fi
  add "$b" GOLDEN_CLEAN_FWD -i wg0 -j DROP
  add "$b" GOLDEN_CLEAN_FWD -o wg0 -j DROP
  jump "$b" FORWARD GOLDEN_CLEAN_FWD
done
if [[ $CHECK != --check ]] && ! iptables -w -t nat -C POSTROUTING -s 10.66.66.0/24 -o "$WAN" -j MASQUERADE 2>/dev/null; then
  [[ $CHECK != --check ]] || exit 1
  iptables -w -t nat -A POSTROUTING -s 10.66.66.0/24 -o "$WAN" -j MASQUERADE
fi
[[ $CHECK == --check ]] || exit 0
# Read-only ordered snapshots, one full -S per compatibility table/family.
python3 -I - "$WAN" "/opt/golden-clean/firewall.approved" "/opt/golden-clean/firewall.extended.approved" "$REVIEW" <<'FIREWALL_PY'
import sys,subprocess,re,shlex,os,stat
wan,path,extra_path,review=sys.argv[1:]
def check(ok):
 if not ok:sys.exit('CHECK: firewall snapshot mismatch')
def norm(row):
 a=shlex.split(row)
 fields=[]
 while a:
  k=a.pop(0)
  check(bool(a))
  v=a.pop(0)
  if k=='-m' and v in ('udp','tcp'):continue
  if k in ('-s','-d'):v=v.removesuffix('/32')
  if k=='--ctstate':v=','.join(sorted(v.split(',')))
  fields.append((k,v))
 return sorted(fields)
def approval(path):
 try:fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 except FileNotFoundError:return []
 with os.fdopen(fd,'rb') as f:
  st=os.fstat(f.fileno())
  check(stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_gid==0 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o600 and st.st_size<=131072)
  raw=f.read(131073);check(len(raw)<=131072)
  return raw.decode('ascii').splitlines()
tables={'filter':('INPUT','FORWARD','OUTPUT'),'nat':('PREROUTING','INPUT','OUTPUT','POSTROUTING'),'raw':('PREROUTING','OUTPUT'),'mangle':('PREROUTING','INPUT','FORWARD','OUTPUT','POSTROUTING'),'security':('INPUT','FORWARD','OUTPUT')}
managed={'INPUT','FORWARD','GOLDEN_CLEAN_IN','GOLDEN_CLEAN_FWD'}
def expected_rules(chain,ipv4):
 src='-i wg0 -s 10.66.66.0/24 '
 out=src+'-o '+wan+' '
 if chain=='GOLDEN_CLEAN_IN':
  expected=['-i lo -j RETURN']
  if ipv4:
   expected+=['-i '+wan+' -p udp --dport 51820 -j ACCEPT']
   expected+=[src+'-d 10.66.66.1 -p '+pr+' --dport '+port+' -j ACCEPT' for pr,port in [('tcp','53'),('udp','53'),('tcp','8888')]]
  expected+=['-p tcp -m multiport --dports 53,80,443,5335,8080,8443,8888 -j DROP','-p udp -m multiport --dports 53,5335 -j DROP','-i wg0 -j DROP']
 else:
  expected=[]
  if ipv4:
   expected+=[out+'-d '+net+' -j DROP' for net in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')]
   expected+=['-i wg0 -d 169.254.0.0/16 -j DROP',out+'-j ACCEPT','-i '+wan+' -o wg0 -d 10.66.66.0/24 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT']
  expected+=['-i wg0 -j DROP','-o wg0 -j DROP']
 return expected
external=[]; extra=[]
try:
 for bin in ('iptables','ip6tables'):
  ipv4=bin=='iptables'
  for table,builtins in tables.items():
   # Missing/unreadable tables fail; never silently equate an error to empty.
   raw=subprocess.check_output([bin,'-w','-t',table,'-S'],text=True,timeout=4)
   check(len(raw)<=262144)
   policies={}; custom=[]; rules={}
   for row in raw.splitlines():
    a=row.split(maxsplit=2)
    check(len(a)>=2 and re.fullmatch(r'[A-Za-z0-9_.+-]{1,28}',a[1]))
    op,chain=a[:2]
    if op=='-P':
     check(len(a)==3 and chain in builtins and chain not in policies and a[2] in ('ACCEPT','DROP'))
     policies[chain]=a[2]
    elif op=='-N':
     check(len(a)==2 and chain not in builtins and chain not in custom)
     custom.append(chain)
    elif op=='-A':
     check(len(a)==3)
     rules.setdefault(chain,[]).append(a[2])
    else:check(False)
   check(set(policies)==set(builtins) and set(rules)<=set(policies)|set(custom))
   req={'GOLDEN_CLEAN_IN','GOLDEN_CLEAN_FWD'} if table=='filter' else set()
   check(req<=set(custom))
   for chain in custom:
    if chain not in req:
     check(not chain.startswith('GOLDEN_CLEAN_'))
     extra.append(bin+' '+table+' -N '+chain)
   for chain in (*builtins,*custom):
    items=list(rules.get(chain,[])); prefix='-A '+chain+' '
    check(len(items)==len(set(items)))
    primary=table=='filter' and chain in managed or table=='nat' and chain=='POSTROUTING'
    dst=external if primary else extra
    if chain in policies and policies[chain]!='ACCEPT':
     dst.append(bin+' '+table+' -P '+chain+' '+policies[chain])
    if table=='filter' and chain in ('INPUT','FORWARD'):
     check(items and items.pop(0)=='-j GOLDEN_CLEAN_'+('IN' if chain=='INPUT' else 'FWD'))
    elif table=='filter' and chain in req:
     check(list(map(norm,items))==list(map(norm,expected_rules(chain,ipv4))))
     continue
    elif table=='nat' and chain=='POSTROUTING' and ipv4:
     check(items and norm(items.pop())==norm('-s 10.66.66.0/24 -o '+wan+' -j MASQUERADE'))
    dst.extend(bin+' '+table+' '+prefix+x for x in items)
 for line in external+extra:
  check('GOLDEN_CLEAN_' not in line and not ('8888' in line and '-j ACCEPT' in line))
  check(not ('POSTROUTING' in line and '10.66.66.0/24' in line and 'MASQUERADE' in line))
 if review in ('1','2'):
  for row in external if review=='1' else extra:print(row)
 else:
  check(external==approval(path) and extra==approval(extra_path))
except (OSError,ValueError,subprocess.SubprocessError,UnicodeError):
 sys.exit('CHECK: firewall snapshot unavailable or invalid')
FIREWALL_PY
