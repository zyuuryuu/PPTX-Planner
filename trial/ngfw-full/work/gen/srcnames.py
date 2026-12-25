_G='Device Configuration Guide 7.7'; _A='Administration Guide 7.7'
_LOCAL={'threat-protection-best-practices':('Threat Protection Best Practices','10.1 版'),'intrusion-policy-73':('Intrusion Policy','7.3 版'),'whats-new-in-101':("What's New in 10.1",'10.1 版')}
_SN={'snort-intro':'Introduction'}
def url(n):
    b=n[:-4]
    if b.startswith('snort-') and b!='snort-3-adoption':
        return 'https://docs.snort.org/'+b[6:].replace('rules_headers_','rules/headers/').replace('rules_options_general_','rules/options/general/').replace('rules_options_payload_','rules/options/payload/').replace('rules_options_non_payload_','rules/options/non_payload/').replace('rules_index','rules/index').replace('misc_','misc/')+'.html'
    return 'https://secure.cisco.com/secure-firewall/docs/'+b
_CAP=dict(snortml='SnortML',eve='EVE',mitre='MITRE',ttp='TTP',fmc='FMC')
def srcname(src,title):
    if 'docs.snort.org' in src: return 'Snort 3 Rule Writing Guide(docs.snort.org、2026-12 閲覧)','2026-12 閲覧'
    if 'github.com/snort3' in src: return 'Snort 3 のソースコード(github.com/snort3、2026-12 閲覧)','2026-12 閲覧'
    if src.startswith('http'):
        s=src.split('/')[-1].split('#')[0]; b=s[:-5]
        t=WWW[b]
        if '/device-config/' in src: return f'{t}({_G})','7.7 版'
        if '/admin/' in src: return f'{t}({_A})','7.7 版'
        return f'{t}(cisco.com、2026-12 閲覧)','2026-12 閲覧'
    b=src[:-4]
    if b.startswith('snort-') and b!='snort-3-adoption': return 'Snort 3 Rule Writing Guide(docs.snort.org、2026-12 閲覧)','2026-12 閲覧'
    if b in _LOCAL: return f'{_LOCAL[b][0]}(secure.cisco.com、{_LOCAL[b][1]})',{'10.1 版':'2026-09'}.get(_LOCAL[b][1],'2026-08')
    t=LOC[b]; d='2026年12月' if b in('advanced-logging','tenable-connector') else '2026年8月'
    return f'{t}(secure.cisco.com、{d})',d.replace('年','-').replace('月','') if b in('advanced-logging','tenable-connector') else '2026-08'
WWW={'access-policies':'Access Control Policies','c_access_control_rule_configuration_to_perform_intrusion_prevention_snort3':'Access Control Rule Configuration to Perform Intrusion Prevention','health-dashboards':'Dashboards','workflows-workflows':'Workflows','workflows-event-search':'Event Search','report-alert-responses':'External Alerting','tools-import-export':'Import/Export','health-audit':'Audit','system-updates':'Updates','health-troubleshoot':'Troubleshooting','events-intrusion':'Intrusion Events','encrypted-traffic-eve':'Encrypted Visibility Engine','advanced-access-threat-detection':'Threat Detection','get-started-deployment':'Configuration Deployment','t_editing_snort_3_intrusion_policies':'Edit Snort 3 Intrusion Policies','events-file-malware':'File/Malware Events','objects-object-mgmt':'Object Management','access-url-filtering':'URL Filtering','analysis-unified-events':'Unified Events','system-config':'System Configuration','access-security-intelligence':'Security Intelligence','advanced-access-file':'File Policies','events-connect-logging':'Connection Logging','events-connection-secint':'Connection Events','analysis-context-explorer':'Context Explorer','events-host-profiles':'Host Profiles','analysis-lookup':'Lookups','access-rules':'Access Control Rules','health-health':'Health','g_tuning_intrusion_policies_using_rules':'Tune Intrusion Policies Using Rules','advanced-access-prefilter':'Prefilter Policies','get-started-overview':'Management Center Overview','get-started-device-registration':'Device Registration','intrusion-overview':'Intrusion Overview','interfaces-settings-ifcs-ips':'Inline Sets and Passive Interfaces'}
LOC={'snort-3-adoption':'Snort 3 Adoption','access-control-policy':'Access Control Policy','discovery-policy':'Network Discovery Policy','tenable-connector':'Tenable Connector','snortml-machine-learning-based-exploit-detection':'SnortML','threat-capabilities-of-cisco-secure-firewall':'Threat Capabilities of Cisco Secure Firewall','elephant-flow-throttling':'Elephant Flow Throttling','port-scan-detection':'Port Scan Detection','secure-firewall':'Cisco Secure Firewall','logging-best-practices':'Logging Best Practices','malware-and-file-policy':'Malware and File Policy','policy-analyzer-and-optimizer':'Policy Analyzer and Optimizer','cloud-delivered-firewall-management-center':'Cloud-Delivered Firewall Management Center','understanding-eve':'Understanding EVE','advanced-logging':'Advanced Logging','encrypted-visibility-engine':'Encrypted Visibility Engine','application-control':'Application Control','security-content-tagging':'Security Content Tagging','eve-exception-list':'EVE Exception List','decryption-policy':'Decryption Policy','mitre-ttp-in-malware-events':'MITRE TTP in Malware Events'}
WWW.update({'discovery-policies':'Network Discovery Policies','interfaces-settings-device':'Device Settings','tools-backup':'Backup/Restore','advanced-access-elephant-flow':'Elephant Flow Detection','system-licenses':'Licenses'})
