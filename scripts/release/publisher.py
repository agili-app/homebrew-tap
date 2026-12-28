#!/usr/bin/env python3
"""Release orchestration. Only the signing job produces publishable bundles."""
import argparse
import base64
from http.client import HTTPSConnection
import json
import os
import re
from urllib.parse import urlsplit
import urllib.request

from transfer import grant, receive, stage_signed
from common import PRODUCTS, ReleaseError, approved_source, run_cli, source_version, targets, validate_packages
from releases import Publisher
from storage import R2


def github(path):
    request = urllib.request.Request('https://api.github.com/repos/' + path,
                                    headers={'Authorization': 'Bearer ' + os.environ['SOURCE_TOKEN'], 'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def trigger_deploy_webhook(record, hook):
    if record.get('channel') != 'stable':
        print('Preview release does not trigger deployment webhook; skipped.')
        return False
    if not hook:
        print('Deployment webhook is empty; skipped.')
        return False
    parsed = urlsplit(hook)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.query or parsed.fragment or parsed.username is not None or any(c.isspace() for c in hook):
        raise ReleaseError('webhook must be absolute HTTPS without credentials, query or fragment')
    # The URL path is a credential. Keep it out of child processes and never follow redirects.
    connection = HTTPSConnection(parsed.hostname, parsed.port, timeout=30)
    try:
        connection.request('POST', parsed.path or '/')
        with connection.getresponse() as response:
            if not 200 <= response.status < 300:
                raise ReleaseError(f'deployment webhook returned HTTP {response.status}')
    finally:
        connection.close()
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['plan', 'grant', 'receive', 'stage', 'publish', 'webhook', 'cleanup'])
    parser.add_argument('--product', required=True, choices=PRODUCTS)
    parser.add_argument('--run-id', default=os.environ.get('RELEASE_RUN_ID') or os.environ.get('GITHUB_RUN_ID'))
    parser.add_argument('--platform')
    parser.add_argument('--arch')
    args = parser.parse_args()
    if not args.run_id:
        parser.error('--run-id is required outside GitHub Actions')
    if not re.fullmatch(r'[1-9][0-9]*', args.run_id):
        parser.error('--run-id must be a positive integer string')
    if args.command != 'cleanup' and os.environ.get('GITHUB_RUN_ATTEMPT', '1') != '1':
        raise ReleaseError('workflow reruns are disabled; start a new workflow_dispatch release')
    if args.command in ('grant', 'receive', 'stage') and (not args.platform or not args.arch):
        parser.error('--platform and --arch are required for target jobs')
    publisher = Publisher(R2(), args.product, os.environ.get('DOWNLOAD_BASE_URL'))
    if args.command == 'plan':
        rebuild_input = os.environ.get('RELEASE_REBUILD', 'false')
        if rebuild_input not in {'true', 'false'}:
            raise ReleaseError('RELEASE_REBUILD must be true or false')
        rebuild = rebuild_input == 'true'
        state, _ = publisher.state()
        if str(args.run_id) in state['runs']:
            raise ReleaseError('run already reserved; start a new workflow_dispatch release')
        repo = PRODUCTS[args.product]['repo']
        channel = os.environ['CHANNEL']
        branch_name = os.environ.get('SOURCE_BRANCH') or 'main'
        requested = source_version(channel, branch_name, os.environ.get('VERSION', ''))
        branch = github(repo + '/branches/' + branch_name)
        sha = approved_source(os.environ.get('SOURCE_REF', ''), branch_name, branch)
        doc = github(repo + '/contents/scripts/release/platforms.json?ref=' + sha)
        platforms = json.loads(base64.b64decode(doc['content']))
        if platforms.get('signing') != 'detached-v1':
            raise ReleaseError('source must support detached-v1 signing')
        matrix = targets(platforms)
        pkg_doc = github(repo + '/contents/scripts/release/packages.json?ref=' + sha)
        packages = validate_packages(json.loads(base64.b64decode(pkg_doc['content'])), args.product)
        record = publisher.reserve(args.run_id, channel, requested, os.environ.get('BUMP', 'patch'),
                                   sha, matrix, source_ref=branch_name, rebuild=rebuild, packages=packages)
        publisher.prune_stages(args.run_id)
        with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
            output.write('sha=' + record['sourceSha'] + '\nrepo=' + repo
                         + '\nmatrix=' + json.dumps({'include': record['matrix']})
                         + '\nupdater=' + PRODUCTS[args.product]['updater']
                         + '\ncredentials=' + json.dumps(PRODUCTS[args.product]['credentials']) + '\n')
    elif args.command == 'cleanup':
        publisher.cleanup_run(args.run_id)
    elif args.command == 'grant':
        grant(publisher, args.run_id, args.platform, args.arch)
    elif args.command == 'receive':
        receive(publisher, args.run_id, args.platform, args.arch, os.environ['INPUT_SHA256'])
    elif args.command == 'stage':
        stage_signed(publisher, args.run_id, args.platform, args.arch)
    elif args.command == 'publish':
        publisher.publish(args.run_id, json.loads(os.environ['SIGNED_DIGESTS']))
        print('Native release metadata completed.')
    else:
        record = publisher.reservation(args.run_id)
        if record['status'] != 'published':
            raise ReleaseError('webhook requires completed release')
        trigger_deploy_webhook(record, os.environ.pop('DEPLOY_WEBHOOK_URL', ''))


if __name__ == '__main__':
    run_cli(main)
