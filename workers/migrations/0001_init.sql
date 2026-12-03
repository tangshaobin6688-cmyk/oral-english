CREATE TABLE IF NOT EXISTS sentences (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  category TEXT NOT NULL,
  en TEXT NOT NULL,
  cn TEXT NOT NULL,
  phonetic TEXT NOT NULL DEFAULT '',
  tip TEXT NOT NULL DEFAULT '',
  source TEXT NOT NULL DEFAULT 'category',
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+8 hours'))
);

CREATE INDEX IF NOT EXISTS idx_sentences_category ON sentences(category);
CREATE INDEX IF NOT EXISTS idx_sentences_source ON sentences(source);
CREATE UNIQUE INDEX IF NOT EXISTS uq_sentences_source_en ON sentences(source, en);

CREATE TABLE IF NOT EXISTS favorites (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  device_id TEXT NOT NULL DEFAULT '',
  en TEXT NOT NULL,
  cn TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+8 hours'))
);

CREATE INDEX IF NOT EXISTS ix_favorites_device_id ON favorites(device_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_favorites_device_en ON favorites(device_id, en);
CREATE INDEX IF NOT EXISTS idx_favorites_device_created
  ON favorites(device_id, created_at DESC, id DESC);
