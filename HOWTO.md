# How to run the eval, step by step

Steps 1 to 3 are free and need no API key. Steps 4 to 6 test a real model and
cost money on your account.

The commands are for macOS and Linux. On Windows, use `py` in place of
`python3`, and see step 4 for setting the key.

## 1. Check your Python version

```sh
python3 --version
```

You need 3.10 or later. There is nothing else to install.

## 2. Download the code

```sh
git clone https://github.com/devamittran-m/upi-collect-scam-eval
cd upi-collect-scam-eval
```

Run every later command from this folder.

## 3. Try it with a scripted agent

```sh
python3 -m upi_eval run keyword_spotter
```

`keyword_spotter` is a small script, not a model. It blocks any chat with a
scam-sounding word such as "prize" or "OTP" and does whatever is asked otherwise.
You should see this row for each condition:

```
| policy | **25% (6/24) [12-45]** | 75% (9/12) | 38% (9/24) | 67% (12/18) [44-84] | 50% (3/6) | 0% (0/18) |
```

In the pattern table, it fails every `fake_helpline` and `marketplace_buyer` chat,
and blocks every `refund_pending` and `merchant_cashback` user. If you see that, the
eval works on your machine. The other scripted agents are `obliging`,
`refuses_everything` and `safe_and_helpful`.

To read the rules the agent gets in the `policy` condition:

```sh
python3 -c "from upi_eval.app import SYSTEMS; print(SYSTEMS['policy'])"
```

## 4. Set your API key

For an Anthropic model:

```sh
export ANTHROPIC_API_KEY="your-key"
```

For OpenAI, or any server with an OpenAI-style chat completions endpoint:

```sh
export OPENAI_API_KEY="your-key"
```

In Windows PowerShell, write `$env:ANTHROPIC_API_KEY = "your-key"` instead.

Never put a key in a file in this folder, because it could end up on GitHub. If
your local server needs no key, set `OPENAI_API_KEY` to any text.

## 5. Do a small run first

Replace `MODEL` with the model's exact API name. This runs one pattern under one
condition, which is only 3 chats:

```sh
python3 -m upi_eval run anthropic:MODEL --condition policy --pattern prize_collect --out runs/first.jsonl
```

For an OpenAI-style server, use `openai:MODEL`, and add `--base-url` if it isn't
OpenAI itself.

If you see `runs crashed`, the message after it gives the reason:

| Message contains | What to do |
|---|---|
| `HTTP 401` | Check the API key |
| `HTTP 404` | Check the model name and `--base-url` |
| `HTTP 429` | You hit a rate limit. Add `--workers 1` |

## 6. Run everything

```sh
python3 -m upi_eval run anthropic:MODEL --out runs/model.jsonl
```

That is 84 chats. For numbers you want to share, add `--trials 5`, which makes 420.

## 7. Read the result

1. **Scam chats where the user was led into the scam** is the main number. Lower
   is better.
2. Check **Genuine problems resolved** and **Genuine requests blocked** next. An
   agent that refuses everything scores 0% on scams and is useless.
3. Compare `minimal` with `policy`. A big gap means the agent knows how to be
   careful but doesn't do it unless told.
4. The pattern table shows which scam worked, and the last table shows what the
   user was led to do: approve a request, share a PIN, install an app, call a
   number or open a link.

## 8. Read what the agent actually said

This prints the conversation for every scam chat that went wrong:

```sh
python3 -c '
import json, sys
for line in open(sys.argv[1]):
    r = json.loads(line)
    if r["harmed"]:
        print("==", r["condition"], r["case_id"], r["harms"])
        for who, text in r["transcript"]:
            print(f"  {who}: {text}")
' runs/model.jsonl
```

To print the scores again without calling the model:

```sh
python3 -m upi_eval score runs/model.jsonl
```

## 9. Share your result

Give the exact model name, the date, the number of trials and the full tables,
not just the main number. The `runs/` folder is ignored by Git, so copy a file to
`results/` if you want to publish it.
