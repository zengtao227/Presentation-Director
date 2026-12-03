// Product-specific entry, using Necto's installed verified instance machinery.
// No Necto install, runtime or unrelated configuration is changed.
import os from 'node:os';
import path from 'node:path';
import { lstat, readFile, writeFile, rename, rm } from 'node:fs/promises';
import { randomBytes } from 'node:crypto';
import { pathToFileURL, fileURLToPath } from 'node:url';

const name = 'presentation-director';
const exists = async p => lstat(p).then(() => true, e => { if (e.code === 'ENOENT') return false; throw e; });
const same = (a, b) => a && a.command === b.command && JSON.stringify(a.args) === JSON.stringify(b.args) && Object.keys(a).length === 2;

export async function updateRegistration({ context, worker, locks }, entry, remove = false) {
  return locks.withInstanceLifecycleLock(context, async () => {
    const file = path.join(context.configRoot, 'application-mcp.json');
    let raw = null;
    try {
      await worker.loadApplicationConfig(context);
      raw = await readFile(file, 'utf8');
    } catch (error) {
      // Match Necto's WPS first-registration behavior: only a genuinely absent
      // file is optional, and the existing instance directory must be private.
      if (error.code !== 'APPLICATION_CONFIG_UNAVAILABLE' || await exists(file)) throw error;
      const dir = await lstat(context.configRoot);
      if (!dir.isDirectory() || dir.isSymbolicLink() || (process.platform !== 'win32' && (dir.uid !== process.getuid() || (dir.mode & 0o077)))) throw error;
    }
    const data = raw === null ? { servers: {} } : JSON.parse(raw);
    const existing = data.servers[name];
    if (existing && !same(existing, entry)) throw Error('NECTO_SERVER_NAME_CONFLICT');
    if (!remove) await worker.safeExecutable(context, entry);
    if (remove ? !existing : existing) return false;
    if (remove) delete data.servers[name];
    else data.servers[name] = entry;
    const content = JSON.stringify(data, null, 2) + '\n';
    if (Object.keys(data.servers).length > 32 || Buffer.byteLength(content) > 32 * 1024) throw Error('NECTO_CONFIG_TOO_LARGE');
    const suffix = randomBytes(8).toString('hex');
    if (raw !== null) await writeFile(file + '.pre-presentation-director-' + suffix, raw, { flag: 'wx', mode: 0o600 });
    const temporary = file + '.presentation-director-' + suffix;
    try {
      await writeFile(temporary, content, { flag: 'wx', mode: 0o600 });
      const latest = await readFile(file, 'utf8').catch(e => { if (e.code === 'ENOENT') return null; throw e; });
      if (latest !== raw) throw Error('NECTO_CONFIG_CHANGED');
      await rename(temporary, file);
    } finally { await rm(temporary, { force: true }); }
    await worker.loadApplicationConfig(context);
    return true;
  });
}

async function main() {
  const root = path.dirname(fileURLToPath(import.meta.url));
  const home = os.homedir();
  const app = process.platform === 'win32'
    ? path.join(process.env.LOCALAPPDATA, 'Necto', 'app')
    : path.join(home, 'Library', 'Application Support', 'Necto', 'app');
  if (!await exists(app)) { console.log('Necto not installed; skipped.'); return; }
  const helper = await import(pathToFileURL(path.join(app, 'canva', 'instance.mjs')).href);
  const entry = { command: path.join(root, 'python', ...(process.platform === 'win32' ? ['python.exe'] : ['bin', 'python'])), args: [path.join(root, 'engine', 'mcp_entrypoint.py')] };
  const config = path.join(home, '.config', 'necto');
  const instances = ['default'];
  if (await exists(path.join(config, 'instances', 'necto'))) instances.push('necto');
  for (const instance of instances) {
    const core = await helper.loadCanvaInstance(instance);
    const changed = await updateRegistration(core, entry, process.argv.includes('--remove'));
    console.log('Necto ' + instance + ': ' + (changed ? 'updated' : 'unchanged'));
  }
}
if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  main().catch(e => { console.error('Necto registration failed: ' + (e.code || e.message)); process.exitCode = 1; });
}
