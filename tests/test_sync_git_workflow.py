"""Ejecuta el bloque real del YAML contra repositorios Git locales descartables."""
import gzip
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import textwrap
import unittest


WORKFLOW = Path(__file__).resolve().parents[1] / '.github/workflows/sync-prices.yml'
DATA = ('src/data/live-prices.json', 'src/data/price-history.json.gz', 'src/data/sources.json')


def step_block(name):
    text = WORKFLOW.read_text(encoding='utf8')
    marker = '      - name: ' + name + '\n'
    return text.split(marker, 1)[1].split('\n      - ', 1)[0]


def save_script():
    return textwrap.dedent(step_block('Guardar datos e historial y estado de fuentes').split('        run: |\n', 1)[1])


class SyncGitWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='radar-git-test-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        # file impide acceder a GitHub u otros protocolos durante estas pruebas.
        self.env = dict(os.environ, GIT_ALLOW_PROTOCOL='file', GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CONFIG_NOSYSTEM='1', GIT_TERMINAL_PROMPT='0', GITHUB_REF='refs/heads/main')
        self.remote = self.root / 'origin.git'
        self.writer = self.root / 'writer'
        self.runner = self.root / 'runner'
        self.git(self.root, 'init', '--bare', '--initial-branch=main', str(self.remote))
        self.git(self.root, 'clone', str(self.remote), str(self.writer))
        self.git(self.writer, 'config', 'user.name', 'Fixture')
        self.git(self.writer, 'config', 'user.email', 'fixture@example.invalid')
        self.old = {'id': 'fixture', 'query_date': '2026-01-01T00:00:00+00:00', 'current_price': 10}
        self.new = {**self.old, 'query_date': '2026-01-02T00:00:00+00:00', 'current_price': 11}
        self.write_data(self.writer, [self.old])
        (self.writer / 'src/data/branches.json').write_text('[]\n')
        self.git(self.writer, 'add', '.')
        self.git(self.writer, 'commit', '-m', 'fixture inicial')
        self.git(self.writer, 'push', 'origin', 'main')
        # Equivale al checkout superficial y detached de Actions.
        self.git(self.root, 'clone', '--depth=1', self.remote.as_uri(), str(self.runner))
        self.git(self.runner, 'checkout', '--detach')
        self.base = self.head(self.runner)
        self.initial_remote = self.head(self.remote, 'refs/heads/main')

    def git(self, cwd, *args):
        result = subprocess.run(['git', *args], cwd=cwd, env=self.env, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode, 0, result.stdout)
        return result.stdout.strip()

    def head(self, repo, ref='HEAD'):
        return self.git(repo, 'rev-parse', ref)

    def write_data(self, repo, rows):
        folder = repo / 'src/data'
        folder.mkdir(parents=True, exist_ok=True)
        (folder/'live-prices.json').write_text(json.dumps({'observations': rows}))
        (folder/'price-history.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode(), mtime=0))
        (folder/'sources.json').write_text(json.dumps({'fixture': {'status': 'ok', 'count': len(rows)}}))

    def files(self, repo):
        return {name: (repo/name).read_bytes() for name in DATA}

    def run_save(self):
        return subprocess.run(['bash', '-e', '-o', 'pipefail', '-c', save_script()],
                              cwd=self.runner, env=self.env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def advance_remote(self, data=False):
        if data:
            self.write_data(self.writer, [self.old, {**self.new, 'id': 'otra-consulta'}])
        else:
            (self.writer/'revision.txt').write_text('cambio concurrente\n')
        self.git(self.writer, 'add', '.')
        self.git(self.writer, 'commit', '-m', 'fixture concurrente')
        self.git(self.writer, 'push', 'origin', 'main')
        return self.head(self.remote, 'refs/heads/main')

    def assert_retained(self, expected, remote_head, local_head):
        self.assertEqual(self.files(self.runner), expected)
        self.assertEqual(self.head(self.remote, 'refs/heads/main'), remote_head)
        self.assertEqual(self.head(self.runner), local_head)
        self.assertFalse((self.runner/'.git/rebase-merge').exists())
        self.assertFalse((self.runner/'.git/rebase-apply').exists())

    def test_saves_only_data_with_dirty_branches_and_preserves_history(self):
        self.write_data(self.runner, [self.old, self.new])
        branches = self.runner/'src/data/branches.json'
        branches.write_text('[{"id":"fixture"}]\n')
        result = self.run_save()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.head(self.runner), self.head(self.remote, 'refs/heads/main'))
        changed = self.git(self.runner, 'diff-tree', '--no-commit-id', '--name-only', '-r', 'HEAD').splitlines()
        self.assertEqual(sorted(changed), sorted(DATA))
        history = subprocess.check_output(
            ['git', '-C', str(self.remote), 'show', 'main:src/data/price-history.json.gz'], env=self.env)
        self.assertEqual(json.loads(gzip.decompress(history)), [self.old, self.new])
        self.assertEqual(branches.read_text(), '[{"id":"fixture"}]\n')
        self.assertEqual(self.git(self.remote, 'show', 'main:src/data/branches.json'), '[]')

    def test_no_changes_creates_no_commit_or_push(self):
        (self.runner/'src/data/branches.json').write_text('[{"id":"fixture"}]\n')
        # Incluso un origin inaccesible no debe consultarse si no hay datos nuevos.
        self.git(self.runner, 'remote', 'set-url', 'origin', str(self.root/'ausente.git'))
        result = self.run_save()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn('Sin cambios', result.stdout)
        self.assertEqual(self.head(self.runner), self.base)
        self.assertEqual(self.head(self.remote, 'refs/heads/main'), self.initial_remote)

    def test_fetch_failure_is_visible_and_retains_data(self):
        self.write_data(self.runner, [self.old, self.new]); expected = self.files(self.runner)
        self.git(self.runner, 'remote', 'set-url', 'origin', str(self.root/'ausente.git'))
        result = self.run_save()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('::error::No se pudo comprobar main', result.stdout)
        self.assert_retained(expected, self.initial_remote, self.base)

    def test_advanced_code_or_prices_stop_before_commit(self):
        self.write_data(self.runner, [self.old, self.new]); expected = self.files(self.runner)
        for data in (False, True):
            with self.subTest(remote_changes_data=data):
                advanced = self.advance_remote(data)
                remote_data = self.files(self.writer)
                result = self.run_save()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('::error::main cambió', result.stdout)
                self.assert_retained(expected, advanced, self.base)
                for path in DATA:
                    actual = subprocess.check_output(['git','-C',str(self.remote),'show','main:'+path],env=self.env)
                    self.assertEqual(actual, remote_data[path])

    def test_rejected_push_is_visible_and_retains_local_commit(self):
        self.write_data(self.runner, [self.old, self.new]); expected = self.files(self.runner)
        hook = self.remote/'hooks/update'; hook.write_text('#!/bin/sh\nexit 1\n'); hook.chmod(0o755)
        result = self.run_save()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('::error::Git rechazó el guardado', result.stdout)
        self.assertNotEqual(self.head(self.runner), self.base)
        self.assert_retained(expected, self.initial_remote, self.head(self.runner))

    def test_race_after_fetch_does_not_overwrite_remote(self):
        self.write_data(self.runner, [self.old, self.new]); expected = self.files(self.runner)
        # Hook local: otra actualización llega después de fetch y antes del push.
        script = self.root/'advance.py'
        script.write_text('import subprocess, pathlib, os\n'
                          f'r=pathlib.Path({str(self.writer)!r})\n'
                          'env=dict(os.environ)\n'
                          'for key in ("GIT_DIR","GIT_WORK_TREE","GIT_INDEX_FILE","GIT_PREFIX"):\n'
                          ' env.pop(key,None)\n'
                          '(r/"race.txt").write_text("otra actualizacion")\n'
                          'for args in [("add","race.txt"),("commit","-m","race"),("push","origin","main")]:\n'
                          ' subprocess.run(["git","-C",str(r),*args],check=True,env=env)\n')
        hook=self.runner/'.git/hooks/pre-push'
        hook.write_text('#!/bin/sh\nexec '+shlex.quote(sys.executable)+' '+shlex.quote(str(script))+'\n')
        hook.chmod(0o755)
        result=self.run_save()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('::error::Git rechazó el guardado', result.stdout)
        advanced=self.head(self.remote,'refs/heads/main')
        self.assertNotEqual(advanced,self.initial_remote)
        self.assert_retained(expected, advanced, self.head(self.runner))
        self.assertEqual(self.git(self.remote,'show','main:race.txt'),'otra actualizacion')
        history=subprocess.check_output(['git','-C',str(self.remote),'show','main:src/data/price-history.json.gz'],env=self.env)
        self.assertEqual(json.loads(gzip.decompress(history)),[self.old])

    def test_non_main_dispatch_is_rejected(self):
        self.write_data(self.runner, [self.old, self.new]); expected = self.files(self.runner)
        self.env['GITHUB_REF']='refs/heads/prueba'
        result=self.run_save()
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Solo se permite guardar precios desde main',result.stdout)
        self.assert_retained(expected,self.initial_remote,self.base)

    def test_recovery_artifact_precedes_saving_and_excludes_secrets(self):
        text=WORKFLOW.read_text()
        archive_name='Preservar diagnóstico y estado de fuentes'
        block=step_block(archive_name)
        self.assertLess(text.index('- name: '+archive_name),text.index('- name: Guardar datos'))
        self.assertIn('if: always()',block)
        self.assertIn('name: sync-diagnosis-${{ github.run_id }}-${{ github.run_attempt }}',block)
        paths=block.split('          path: |\n',1)[1].split('          retention-days:',1)[0]
        self.assertEqual(set(paths.split()),set(DATA))
        self.assertIn('retention-days: 7',block)


if __name__=='__main__':
    unittest.main()
