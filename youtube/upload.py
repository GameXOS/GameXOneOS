#!/usr/bin/env python3
"""Authorized YouTube upload, with account verification and duplicate detection."""
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

API='https://www.googleapis.com/youtube/v3/'
EXPECTED_HANDLE='@GameXOS'
OUT=Path('youtube-out')
def request(url, data=None, headers=None, what='API request'):
    try:
        req=urllib.request.Request(url,data=data,headers=headers or {})
        with urllib.request.urlopen(req,timeout=90) as reply:
            return json.load(reply)
    except urllib.error.HTTPError as e:
        raise SystemExit(f'{what} failed: HTTP {e.code}') from None
    except (urllib.error.URLError, TimeoutError, ValueError):
        raise SystemExit(f'{what} failed; check service and authorization') from None

def needed(name):
    value=os.environ.get(name,'').strip()
    if not value:
        raise SystemExit(f'Missing required setting: {name}')
    return value

def main():
    privacy=os.environ.get('YOUTUBE_PRIVACY','').strip() or 'private'
    if privacy not in {'private','unlisted','public'}:
        raise SystemExit('Invalid YOUTUBE_PRIVACY')
    audience=needed('YOUTUBE_MADE_FOR_KIDS').lower()
    if audience not in {'true','false'}:
        raise SystemExit('YOUTUBE_MADE_FOR_KIDS must be true or false; owner must select this')
    token=request('https://oauth2.googleapis.com/token',
                  urllib.parse.urlencode({'client_id':needed('YOUTUBE_CLIENT_ID'),'client_secret':needed('YOUTUBE_CLIENT_SECRET'),'refresh_token':needed('YOUTUBE_REFRESH_TOKEN'),'grant_type':'refresh_token'}).encode(),
                  {'Content-Type':'application/x-www-form-urlencoded'},'OAuth refresh')['access_token']
    headers={'Authorization':'Bearer '+token}
    def get(endpoint,params):
        return request(API+endpoint+'?'+urllib.parse.urlencode(params),headers=headers,what='YouTube '+endpoint)
    intended=get('channels',{'part':'id','forHandle':EXPECTED_HANDLE})['items']
    mine=get('channels',{'part':'id,contentDetails','mine':'true'})['items']
    if len(intended)!=1 or len(mine)!=1 or intended[0]['id']!=mine[0]['id']:
        raise SystemExit('Authorized channel does not match @GameXOS; no upload performed')
    channel_id=mine[0]['id']
    uploads=mine[0]['contentDetails']['relatedPlaylists']['uploads']
    print('Authorized channel matches @GameXOS.')

    # Check the channel uploads list for the exact project/format marker, including private uploads.
    meta=json.loads((OUT/'metadata.json').read_text())
    markers={name:f'GameXOS automation ID: {meta["key"]}/{name}' for name in ('video','shorts')}
    found={}
    page=None
    while True:
        args={'part':'contentDetails','playlistId':uploads,'maxResults':50}
        if page: args['pageToken']=page
        data=get('playlistItems',args)
        ids=[i['contentDetails']['videoId'] for i in data['items']]
        if ids:
            for item in get('videos',{'part':'snippet,status','id':','.join(ids)}).get('items',[]):
                for variant,marker in markers.items():
                    if marker in item['snippet'].get('description','').splitlines():
                        found[variant]=item
        if len(found)==len(markers) or not data.get('nextPageToken'): break
        page=data['nextPageToken']

    def upload(variant,marker):
        path=OUT/f'gamexos-{variant}.mp4'
        title=meta['title']+(' #Shorts' if variant=='shorts' else '')
        body={'snippet':{'title':title,'description':meta['description']+'\n\n'+marker,'categoryId':'28','tags':['GameXOS','GameXIOS']},
              'status':{'privacyStatus':privacy,'selfDeclaredMadeForKids':audience=='true'}}
        boundary='gamexos_'+uuid.uuid4().hex
        data=(f'--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'.encode()+json.dumps(body).encode()
              +f'\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n'.encode()+path.read_bytes()+f'\r\n--{boundary}--\r\n'.encode())
        return request('https://www.googleapis.com/upload/youtube/v3/videos?part=snippet,status&uploadType=multipart&notifySubscribers=false',
                       data,{**headers,'Content-Type':f'multipart/related; boundary={boundary}'},'YouTube upload')

    uploaded=False
    visibility_mismatch=False
    summary=[]
    public_links=[]
    for variant,marker in markers.items():
        existing=found.get(variant)
        if existing:
            print(f'{variant} exists; will not upload a duplicate.')
            item=existing
        else:
            item=upload(variant,marker)
            uploaded=True
        ident=item.get('id','')
        if not re.fullmatch(r'[a-zA-Z0-9_-]{11}',ident):
            raise SystemExit('YouTube did not return a valid video ID')
        if item.get('snippet',{}).get('channelId')!=channel_id:
            raise SystemExit('Unexpected YouTube channel in upload response')
        # Wait for YouTube processing before reporting a public link.
        for _ in range(24):
            result=get('videos',{'part':'status','id':ident}).get('items',[])
            if result:
                status=result[0]['status']
                state=status.get('uploadStatus')
                if state=='processed': break
                if state in {'failed','rejected','deleted'}:
                    raise SystemExit(f'YouTube processing {state}: {ident}')
            time.sleep(10)
        else:
            raise SystemExit(f'Video accepted but processing not verified: {ident}')
        actual=status.get('privacyStatus','unknown')
        url='https://youtu.be/'+ident
        summary.append(f'- {variant}: {url} ({actual}, processed)')
        print(f'{variant}: {url} ({actual}, processed)')
        if actual=='public': public_links.append(url)
        if actual!=privacy:
            visibility_mismatch=True
            print('YouTube applied a different privacy status; no Telegram share unless both are public.')

    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
            f.write('## YouTube results\n'+'\n'.join(summary)+'\n')
    if uploaded and len(public_links)==2 and privacy=='public' and os.environ.get('YOUTUBE_TELEGRAM')=='true':
        bot=needed('TELEGRAM_BOT_TOKEN')
        data=json.dumps({'chat_id':'@gamexoschat','text':meta['title']+'\n\nVideo: '+public_links[0]+'\nShorts: '+public_links[1]}).encode()
        response=request('https://api.telegram.org/bot'+bot+'/sendMessage',data,{'Content-Type':'application/json'},'Telegram')
        if not response.get('ok'): raise SystemExit('Telegram rejected the announcement')
        print('Telegram announcement delivered.')
    if visibility_mismatch:
        raise SystemExit('Actual visibility differs from the owner-selected setting; check YouTube Studio.')

if __name__=='__main__':
    main()
