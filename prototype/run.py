import json,subprocess,sys,os,shutil,time
B='/tmp/claude-0/bench'; DSH='/tmp/claude-0/dshrun/node_modules/.bin/dsh'
TASK="How many lines in app.log have level ERROR, and how many of those say 'payment timeout'? Reply exactly as: errors=<n> timeouts=<m>"
EXPECT=None
env=dict(os.environ,DSH_HOME='/tmp/claude-0/dshhome',DEEPSEEK_API_KEY='sk-dummy',PATH='/tmp/claude-0/node/node-v24.22.3-linux-x64/bin:'+os.environ['PATH'])
rows=[]
HOMES={'readprune':'/tmp/claude-0/dshhome-readprune','strata':'/tmp/claude-0/dshhome-strata'}
for v in sys.argv[1:]:
    env['DSH_HOME']=HOMES.get(v,'/tmp/claude-0/dshhome'); patch=f'{B}/variants/{v}.yml' if os.path.exists(f'{B}/variants/{v}.yml') else f'{B}/variants/baseline.yml'
    ws=f'{B}/run-{v}'; shutil.rmtree(ws,ignore_errors=True); shutil.copytree(f'{B}/ws-task',ws)
    t=time.time()
    p=subprocess.run([DSH,'--profile','headless','--patch',patch,'--json',TASK],cwd=ws,env=env,capture_output=True,text=True,timeout=600)
    u=dict(inp=0,out=0,cr=0,steps=0); final=''
    for line in p.stdout.splitlines():
        try:e=json.loads(line)
        except:continue
        if e.get('phase')=='step_end' and 'usage' in e:
            us=e['usage'];u['inp']+=us['inputTokens'];u['out']+=us['outputTokens'];u['cr']+=us['cacheReadTokens'];u['steps']+=1
        if e.get('type')=='final':final=e.get('text','')
    rows.append(dict(variant=v,secs=round(time.time()-t),final=final.strip()[:60],**u))
    print(rows[-1],flush=True)
json.dump(rows,open(f'{B}/results.json','w'),indent=1)
