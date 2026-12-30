//! The pipeline benchmark in Rust: raw frame text to an updated, sequence-checked book.
//! Same input, same sorted-array ladder and same digest as `core/book.blood`.
use serde::Deserialize;
use std::{borrow::Cow, time::Instant};

const SCALE: u64 = 1_000_000;

#[derive(Deserialize)]
struct Change<'a> {
    #[serde(borrow)] asset_id: Cow<'a, str>,
    #[serde(borrow)] price: Cow<'a, str>,
    #[serde(borrow)] size: Cow<'a, str>,
    #[serde(borrow)] side: Cow<'a, str>,
    #[serde(borrow)] epoch: Cow<'a, str>,
    seq: u64,
}
#[derive(Deserialize)]
struct Row<'a> { #[serde(borrow)] price: Cow<'a, str>, #[serde(borrow)] size: Cow<'a, str> }
#[derive(Deserialize)]
struct Event<'a> {
    #[serde(borrow)] event_type: Cow<'a, str>,
    #[serde(borrow, default)] price_changes: Vec<Change<'a>>,
    #[serde(borrow, default)] bids: Vec<Row<'a>>,
    #[serde(borrow, default)] asks: Vec<Row<'a>>,
    #[serde(borrow, default)] asset_id: Cow<'a, str>,
    #[serde(borrow, default)] epoch: Cow<'a, str>,
    #[serde(default)] seq: u64,
}

fn micro(s: &str) -> Option<u64> {
    let (mut v, mut frac, mut dot, mut digits) = (0u64, 0u32, false, 0);
    for b in s.bytes() {
        match b {
            b'0'..=b'9' => {
                digits += 1;
                if dot { if frac == 6 { if b != b'0' { return None } else { continue } } frac += 1 }
                v = v.checked_mul(10)?.checked_add((b - b'0') as u64)?;
            }
            b'.' if !dot => dot = true,
            _ => return None,
        }
    }
    if digits == 0 { return None }
    v.checked_mul(10u64.pow(6 - frac))
}

#[derive(Clone, Default)]
struct Ladder { keys: Vec<u64>, sizes: Vec<u64> }
impl Ladder {
    fn set(&mut self, key: u64, size: u64) {
        match self.keys.binary_search(&key) {
            Ok(i) if size == 0 => { self.keys.remove(i); self.sizes.remove(i); }
            Ok(i) => self.sizes[i] = size,
            Err(i) if size > 0 => { self.keys.insert(i, key); self.sizes.insert(i, size); }
            Err(_) => {}
        }
    }
}
#[derive(Clone, Default)]
struct Book { bids: Ladder, asks: Ladder, token: String, epoch: String, seq: u64 }
impl Book {
    fn set(&mut self, buy: bool, price: u64, size: u64) {
        assert!(price > 0 && price < SCALE);
        if buy { self.bids.set(price, size) } else { self.asks.set(SCALE - price, size) }
    }
    fn apply(&mut self, raw: &str) -> usize {
        let e: Event = serde_json::from_str(raw).expect("event");
        assert_eq!(e.event_type, "price_change");
        // Validate the whole message before touching the book, as Polyblood does.
        let mut plan = Vec::with_capacity(e.price_changes.len());
        let mut seq = self.seq;
        for c in &e.price_changes {
            if c.asset_id != self.token { continue }
            assert!(c.epoch == self.epoch && c.seq == seq + 1);
            seq = c.seq;
            plan.push((c.side == "BUY", micro(&c.price).expect("price"), micro(&c.size).expect("size")));
        }
        for &(buy, p, s) in &plan { self.set(buy, p, s) }
        self.seq = seq;
        plan.len()
    }
    fn digest(&self) -> u64 {
        let mut h = 0xcbf29ce484222325u64;
        let mut put = |x: u64| for b in x.to_le_bytes() { h = (h ^ b as u64).wrapping_mul(0x100000001b3) };
        put(self.bids.keys.len() as u64);
        for (k, s) in self.bids.keys.iter().zip(&self.bids.sizes) { put(*k); put(*s) }
        put(self.asks.keys.len() as u64);
        for (k, s) in self.asks.keys.iter().zip(&self.asks.sizes) { put(SCALE - *k); put(*s) }
        h
    }
}

fn main() {
    let text = std::fs::read_to_string(std::env::args().nth(1).expect("frames file")).expect("read");
    let frames: Vec<&str> = text.lines().collect();
    let first: Vec<Event> = serde_json::from_str(frames[0]).expect("snapshot");
    let s = &first[0];
    let mut start = Book { token: s.asset_id.to_string(), epoch: s.epoch.to_string(), seq: s.seq, ..Book::default() };
    for r in &s.bids { start.set(true, micro(&r.price).unwrap(), micro(&r.size).unwrap()) }
    for r in &s.asks { start.set(false, micro(&r.price).unwrap(), micro(&r.size).unwrap()) }
    let (mut times, mut n, mut digest) = (vec![], 0, 0);
    for _ in 0..25 {
        let mut b = start.clone();
        n = 0;
        let t = Instant::now();
        for f in &frames[1..] { n += b.apply(f) }
        times.push(t.elapsed().as_nanos() as u64);
        digest = b.digest();
    }
    times.sort();
    println!("rust serde_json {} {:016x}", (times[12] + n as u64 / 2) / n as u64, digest);
}
