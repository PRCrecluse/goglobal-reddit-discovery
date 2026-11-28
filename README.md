# GoGlobal Reddit Discovery

Turn one problem keyword into a Reddit thread or subreddit shortlist. Each candidate links to Reddit for human review. Confirm audience fit, check recent discussions and current community rules, and record a decision before taking action.

**[Discovery API](https://www.goglobal.to/docs/api#geo-search-posts)** · **[GoGlobal Subreddit Finder](https://www.goglobal.to/find-my-subreddits)** · **[API repository](https://github.com/PRCrecluse/goglobal-api)**

## Run the synthetic walkthrough

Python 3.10 or later. The fixed fixture covers freelance invoices and uses zero credits.

```sh
python3 discover.py posts --keyword 'late freelance invoices'
python3 discover.py subreddits --keyword 'late freelance invoices'
```

The output records a canonical thread or community URL, match information when supplied, and an initial review decision. Scores and risk hints are API outputs. Community rules and actual discussion fit require a separate check.

## Run one live discovery request

Set `GOGLOBAL_API_KEY`. Pick a distinct reference ID per new request and reuse it if retrying that same request. Check the current documentation for credit charges.

```sh
python3 discover.py posts --keyword 'late freelance invoices' --limit 5 --live --reference-id invoice-research-001
```

Live mode calls either Search Reddit posts or Recommend subreddits, once per run. The command returns a shortlist for review. The walkthroughs have been verified with synthetic data.
