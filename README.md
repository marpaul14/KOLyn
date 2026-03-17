# KOLyn — AI-Powered KOL Discovery & Team Assistant

KOLyn is a Slack bot that helps your marketing team discover creators/KOLs (Key Opinion Leaders) across TikTok, Instagram, YouTube, and X. It uses AI to analyze creators, find similar profiles, and serve as your team's influencer marketing advisor.

## What KOLyn Can Do

| Command | What it does |
|---------|-------------|
| `/kolyn-scrape tiktok beauty` | Find beauty creators on TikTok |
| `/kolyn-scrape instagram fitness` | Find fitness creators on Instagram |
| `/kolyn-scrape youtube tech` | Find tech creators on YouTube |
| `/kolyn-scrape x marketing` | Find marketing creators on X |
| `/kolyn-similar <profile_url>` | Find creators similar to a given profile |
| `/kolyn-ask <question>` | Ask KOLyn anything about influencer marketing |
| `/kolyn-gaps` | Identify gaps in your team's strategy |
| `/kolyn-creators` | List all discovered creators |
| `/kolyn-help` | Show all available commands |

You can also **@mention KOLyn** in any channel or **DM KOLyn directly** to chat.

---

## Setup Guide (Step by Step)

### Step 1: Get an Anthropic API Key

This powers KOLyn's AI brain (Claude).

1. Go to [console.anthropic.com](https://console.anthropic.com/)
2. Sign up or log in
3. Go to **Settings** → **API Keys**
4. Click **Create Key**
5. Copy the key (starts with `sk-ant-...`) — you'll need it in Step 3

### Step 2: Create a Slack App

This creates the bot in your Slack workspace.

#### 2a. Create the App

1. Go to [api.slack.com/apps](https://api.slack.com/apps)
2. Click **Create New App** → **From scratch**
3. Name it **KOLyn** and select your workspace
4. Click **Create App**

#### 2b. Enable Socket Mode

1. In your app settings, go to **Socket Mode** (left sidebar)
2. Toggle **Enable Socket Mode** → ON
3. It will ask you to create an App-Level Token:
   - Name it `kolyn-socket`
   - Add the scope `connections:write`
   - Click **Generate**
4. **Copy the token** (starts with `xapp-...`) — you'll need it in Step 3

#### 2c. Add Bot Permissions

1. Go to **OAuth & Permissions** (left sidebar)
2. Scroll to **Bot Token Scopes** and add these:
   - `app_mentions:read` — So KOLyn can see when it's @mentioned
   - `chat:write` — So KOLyn can send messages
   - `commands` — So KOLyn can handle slash commands
   - `im:history` — So KOLyn can read DMs
   - `im:read` — So KOLyn can receive DMs
   - `im:write` — So KOLyn can reply to DMs

#### 2d. Create Slash Commands

1. Go to **Slash Commands** (left sidebar)
2. Click **Create New Command** for each of these:

| Command | Description | Usage Hint |
|---------|-------------|------------|
| `/kolyn-scrape` | Find creators by platform and niche | `tiktok beauty` |
| `/kolyn-similar` | Find similar creators to a profile | `https://tiktok.com/@creator` |
| `/kolyn-ask` | Ask KOLyn anything | `How should we approach tech KOLs?` |
| `/kolyn-gaps` | Identify strategy gaps | *(leave empty)* |
| `/kolyn-creators` | List discovered creators | `tiktok` |
| `/kolyn-help` | Show help | *(leave empty)* |

For each command, set the **Request URL** to: `https://placeholder.com` (Socket Mode doesn't use this, but Slack requires a value)

#### 2e. Enable Events

1. Go to **Event Subscriptions** (left sidebar)
2. Toggle **Enable Events** → ON
3. Under **Subscribe to bot events**, add:
   - `app_mention`
   - `message.im`
4. Click **Save Changes**

#### 2f. Install the App

1. Go to **Install App** (left sidebar)
2. Click **Install to Workspace**
3. Review permissions and click **Allow**
4. **Copy the Bot User OAuth Token** (starts with `xoxb-...`) — you'll need it in Step 3

### Step 3: Configure KOLyn

1. Open a terminal in the KOLyn project folder
2. Run the setup:
   ```bash
   ./setup.sh
   ```
3. Open the `.env` file in a text editor and fill in your keys:
   ```
   ANTHROPIC_API_KEY=sk-ant-your-key-here
   SLACK_BOT_TOKEN=xoxb-your-bot-token-here
   SLACK_APP_TOKEN=xapp-your-app-token-here
   ```
4. Save the file

### Step 4: Start KOLyn

```bash
./run.sh
```

You should see:
```
Starting KOLyn...
KOLyn is online! Listening for commands...
```

### Step 5: Test in Slack

1. Open your Slack workspace
2. Type `/kolyn-help` in any channel
3. You should see KOLyn's command list
4. Try `/kolyn-ask What makes a good micro-influencer?`

---

## How KOLyn Learns

KOLyn uses **progressive learning** — it stores every conversation and interaction in a local database. Over time, it:

- Remembers past questions and answers
- Tracks which creators you've discovered
- Builds a knowledge base of your team's decisions
- Uses this history to give increasingly relevant and personalized advice

The more your team uses KOLyn, the smarter it gets.

---

## Project Structure

```
KOLyn/
├── README.md              ← You are here
├── .env                   ← Your API keys (not committed to git)
├── .env.example           ← Template for API keys
├── requirements.txt       ← Python dependencies
├── setup.sh               ← One-time setup script
├── run.sh                 ← Start the bot
├── kolyn/
│   ├── bot.py             ← Slack bot & command routing
│   ├── config.py          ← Configuration loading
│   ├── database.py        ← Data storage (SQLite)
│   ├── ai/
│   │   ├── assistant.py   ← Claude-powered team assistant
│   │   ├── analyzer.py    ← Creator similarity analysis
│   │   └── memory.py      ← Progressive learning system
│   ├── scraper/
│   │   ├── tiktok.py      ← TikTok scraper
│   │   ├── instagram.py   ← Instagram scraper
│   │   ├── youtube.py     ← YouTube scraper
│   │   └── x.py           ← X (Twitter) scraper
│   └── utils/
│       └── helpers.py     ← Shared utilities
└── tests/
    └── test_basic.py      ← Basic tests
```

---

## Troubleshooting

**"Missing required environment variable"**
→ Make sure you've copied `.env.example` to `.env` and filled in all the keys.

**"Python 3 is not installed"**
→ Install Python 3.11+ from [python.org/downloads](https://www.python.org/downloads/)

**Bot doesn't respond to commands**
→ Make sure you created all the slash commands in your Slack App settings (Step 2d)
→ Check that the bot is running (`./run.sh` should show "KOLyn is online!")

**Scraping returns no results**
→ Some platforms block automated access. Try different search terms or run again later.

**"Rate limit" or API errors**
→ You may have hit your Anthropic API usage limit. Check your usage at [console.anthropic.com](https://console.anthropic.com/)

---

## Requirements

- Python 3.11+
- An Anthropic API key ([get one here](https://console.anthropic.com/))
- A Slack workspace where you have admin access
- A computer to run the bot (can be your laptop, or a server for 24/7 uptime)
