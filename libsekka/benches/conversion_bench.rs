//! 変換パフォーマンスベンチマーク

use criterion::{criterion_group, criterion_main, Criterion};

fn conversion_benchmark(_c: &mut Criterion) {
    // Phase 6で実装
}

criterion_group!(benches, conversion_benchmark);
criterion_main!(benches);
