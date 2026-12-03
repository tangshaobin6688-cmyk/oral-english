import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'

const seedPath = fileURLToPath(
  new URL('../../backend/app/data/sentences_seed.json', import.meta.url)
)
const outputPath = fileURLToPath(
  new URL('../seeds/001_sentences.sql', import.meta.url)
)

const rows = JSON.parse(await readFile(seedPath, 'utf8'))
if (!Array.isArray(rows) || rows.length === 0) {
  throw new Error('种子文件必须是非空 JSON 数组')
}

const quote = (value) => `'${String(value ?? '').replaceAll("'", "''")}'`
const values = rows
  .map(
    (row) =>
      `  (${quote(row.category)}, ${quote(row.en)}, ${quote(row.cn)}, ` +
      `${quote(row.phonetic)}, ${quote(row.tip)}, ${quote(row.source)})`
  )
  .join(',\n')

const sql = `-- 由 scripts/generate_seed.mjs 从 backend/app/data/sentences_seed.json 生成，请勿手改。\n` +
  `INSERT OR IGNORE INTO sentences\n` +
  `  (category, en, cn, phonetic, tip, source)\nVALUES\n${values};\n`

await mkdir(fileURLToPath(new URL('../seeds/', import.meta.url)), { recursive: true })
await writeFile(outputPath, sql, 'utf8')
console.log(`已生成 ${rows.length} 条种子数据：${outputPath}`)
