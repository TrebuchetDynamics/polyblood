// The pipeline benchmark in Go with the standard library: raw frame text to an updated,
// sequence-checked book. Same input, ladder and digest as core/book.blood.
package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"slices"
	"time"
)

const scale = 1_000_000

type change struct {
	AssetID string `json:"asset_id"`
	Price   string `json:"price"`
	Size    string `json:"size"`
	Side    string `json:"side"`
	Epoch   string `json:"epoch"`
	Seq     uint64 `json:"seq"`
}
type row struct {
	Price string `json:"price"`
	Size  string `json:"size"`
}
type event struct {
	Type    string   `json:"event_type"`
	Changes []change `json:"price_changes"`
	Bids    []row    `json:"bids"`
	Asks    []row    `json:"asks"`
	AssetID string   `json:"asset_id"`
	Epoch   string   `json:"epoch"`
	Seq     uint64   `json:"seq"`
}

func micro(s string) uint64 {
	var v uint64
	frac, dot, digits := 0, false, 0
	for i := 0; i < len(s); i++ {
		c := s[i]
		switch {
		case c >= '0' && c <= '9':
			digits++
			if dot {
				if frac == 6 {
					if c != '0' {
						panic("precision")
					}
					continue
				}
				frac++
			}
			if v > (math.MaxUint64-9)/10 {
				panic("overflow")
			}
			v = v*10 + uint64(c-'0')
		case c == '.' && !dot:
			dot = true
		default:
			panic("number")
		}
	}
	if digits == 0 {
		panic("empty")
	}
	for ; frac < 6; frac++ {
		if v > math.MaxUint64/10 {
			panic("overflow")
		}
		v *= 10
	}
	return v
}

type ladder struct{ keys, sizes []uint64 }

func (l *ladder) set(key, size uint64) {
	i, found := slices.BinarySearch(l.keys, key)
	switch {
	case found && size == 0:
		l.keys, l.sizes = slices.Delete(l.keys, i, i+1), slices.Delete(l.sizes, i, i+1)
	case found:
		l.sizes[i] = size
	case size > 0:
		l.keys, l.sizes = slices.Insert(l.keys, i, key), slices.Insert(l.sizes, i, size)
	}
}

type op struct {
	buy         bool
	price, size uint64
}
type book struct {
	bids, asks   ladder
	token, epoch string
	seq          uint64
	plan         []op
}

func (b *book) set(buy bool, price, size uint64) {
	if price == 0 || price >= scale {
		panic("price")
	}
	if buy {
		b.bids.set(price, size)
	} else {
		b.asks.set(scale-price, size)
	}
}

func (b *book) apply(raw []byte) int {
	var e event
	if err := json.Unmarshal(raw, &e); err != nil || e.Type != "price_change" {
		panic("event")
	}
	// Validate the whole message before touching the book, as Polyblood does.
	b.plan = b.plan[:0]
	seq := b.seq
	for i := range e.Changes {
		c := &e.Changes[i]
		if c.AssetID != b.token {
			continue
		}
		if c.Epoch != b.epoch || c.Seq != seq+1 {
			panic("sequence")
		}
		seq = c.Seq
		b.plan = append(b.plan, op{c.Side == "BUY", micro(c.Price), micro(c.Size)})
	}
	for _, o := range b.plan {
		b.set(o.buy, o.price, o.size)
	}
	b.seq = seq
	return len(b.plan)
}

func (b *book) digest() uint64 {
	h := uint64(0xcbf29ce484222325)
	put := func(x uint64) {
		for i := 0; i < 8; i++ {
			h = (h ^ (x >> (8 * i) & 255)) * 0x100000001b3
		}
	}
	put(uint64(len(b.bids.keys)))
	for i, k := range b.bids.keys {
		put(k)
		put(b.bids.sizes[i])
	}
	put(uint64(len(b.asks.keys)))
	for i, k := range b.asks.keys {
		put(scale - k)
		put(b.asks.sizes[i])
	}
	return h
}

func main() {
	text, err := os.ReadFile(os.Args[1])
	if err != nil {
		panic(err)
	}
	frames := bytes.Split(bytes.TrimSpace(text), []byte("\n"))
	var first []event
	if err := json.Unmarshal(frames[0], &first); err != nil {
		panic(err)
	}
	var times []int64
	var digest uint64
	n := 0
	for pass := 0; pass < 25; pass++ {
		b := book{token: first[0].AssetID, epoch: first[0].Epoch, seq: first[0].Seq}
		for _, r := range first[0].Bids {
			b.set(true, micro(r.Price), micro(r.Size))
		}
		for _, r := range first[0].Asks {
			b.set(false, micro(r.Price), micro(r.Size))
		}
		n = 0
		t := time.Now()
		for _, f := range frames[1:] {
			n += b.apply(f)
		}
		times = append(times, time.Since(t).Nanoseconds())
		digest = b.digest()
	}
	slices.Sort(times)
	fmt.Printf("go encoding/json %d %016x\n", (times[12]+int64(n)/2)/int64(n), digest)
}
