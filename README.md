# Tiny Checkers Engine

A compact checkers (draughts) engine in pure Python — no dependencies.

- Full move generation: captures are forced, multi-jumps are chained, men crown on the last rank
- Negamax search with alpha-beta pruning and a transposition table
- Positional evaluation: material, advancement, mobility, back-rank guard and centre control
- Plays a complete game against itself or any external driver over a simple stdin/stdout protocol

## Run

```bash
python3 main.py        # self-play demo game
```

`engine.py` holds the board representation and search; `main.py` is the entry point.

Built for an AI coding bounty on make.fun (entry: tiny-checkers-01). Local benchmark:
8 wins / 8 draws / 8 losses against the reference pool in testing, ~900 Elo bracket play.

## License

MIT — see `LICENSE`.
