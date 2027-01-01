// Execute the exact new helper/test contained in the patch using Node's built-in runner.
import { mkdtempSync,readFileSync,mkdirSync,writeFileSync,rmSync } from 'node:fs'
import { dirname,join } from 'node:path'
import { tmpdir } from 'node:os'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'
const base=dirname(fileURLToPath(import.meta.url))
const patch=readFileSync(join(base,'sunshine-log-filter.patch'),'utf8')
const work=mkdtempSync(join(tmpdir(),'sunshine-patch-'))
const wanted=[
  'src_assets/common/assets/web/log_entries.js',
  'tests/web/log_entries.test.js',
]
try {
  writeFileSync(join(work,'package.json'),'{"type":"module"}')
  for(const path of wanted){
    const header='diff --git a/'+path+' b/'+path+'\n'
    const start=patch.indexOf(header)
    if(start<0)throw new Error('Missing patch section '+path)
    const end=patch.indexOf('\ndiff --git ',start+header.length)
    const block=patch.slice(start,end<0?patch.length:end)
    const content=block.split('\n').filter(line=>line.startsWith('+')&&!line.startsWith('+++')).map(line=>line.slice(1)).join('\n')+'\n'
    mkdirSync(dirname(join(work,path)),{recursive:true})
    writeFileSync(join(work,path),path.endsWith('.test.js')?content.replace("from 'vitest'","from 'node:test'"):content)
  }
  const result=spawnSync(process.execPath,['--test',join(work,wanted[1])],{stdio:'inherit'})
  process.exitCode=result.status??1
} finally {rmSync(work,{recursive:true,force:true})}
