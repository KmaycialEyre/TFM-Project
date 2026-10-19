import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
export function repositoryRoot(url) {
  if (process.env.TFM_REPOSITORY_ROOT) return path.resolve(process.env.TFM_REPOSITORY_ROOT);
  let current = path.dirname(fileURLToPath(url));
  while (true) {
    const manifest = path.join(current, 'pyproject.toml');
    if (fs.existsSync(manifest) && fs.readFileSync(manifest, 'utf8').includes('name = "tfm-prime-editing"')) return current;
    const parent = path.dirname(current);
    if (parent === current) throw new Error('TFM Project root not found');
    current = parent;
  }
}
