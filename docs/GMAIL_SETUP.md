# Connect Gmail

Scout can read applications from a Gmail inbox and, after you click Approve, email the reply. You set this up in
the web app: start Scout (`.\start.ps1` or `./start.sh`), open <http://localhost:3000>, and go to **Gmail** in the
sidebar (the page is `/settings/gmail`). Follow the page from top to bottom. No terminal is needed.

![The Gmail settings page](web_gmail_settings.png)

## 1. Set up Google Cloud (once, about 10 minutes)

The page's checklist links straight to each Google page and ticks a step when it is done. Google renamed the "OAuth
consent screen" to **Google Auth Platform**.

1. **Enable the Gmail API:** <https://console.cloud.google.com/apis/library/gmail.googleapis.com>
2. **Branding:** <https://console.developers.google.com/auth/branding>.
   - The first time, click **Get started** and enter an app name and a support email.
   - Choose **External** as the audience, unless your account is in a Google Workspace organisation.
3. **Audience → Test users → Add users:** <https://console.developers.google.com/auth/audience>. Add the Gmail
   address Scout will read. While the app is in *Testing*, only test users can sign in.
4. **Data access → Add or remove scopes:** <https://console.developers.google.com/auth/scopes>. Add
   `https://www.googleapis.com/auth/gmail.readonly` and `https://www.googleapis.com/auth/gmail.send`.
5. **Clients → Create client:** <https://console.developers.google.com/auth/clients>.
   - Choose Application type = **Desktop app**, then click **Create**.
   - Click **Download JSON**.

## 2. Upload credentials.json

Under **2. Upload credentials.json**, choose the file from step 5 and click **Save credentials.json**. Scout checks
the file before it saves it:

- a file that is not JSON is refused;
- a **Web application** client is refused, because Scout signs in like a desktop app;
- the file must be a Desktop client: an `"installed"` section with a `client_id`.

The file is saved as `credentials.json` in the secrets folder (`SCOUT_SECRETS`, the project folder by default). Its
contents are never shown or sent back to the browser.

## 3. Connect

Scout asks for one permission per button (least privilege):

| Button | Permission | Saved as | Used by |
|---|---|---|---|
| **Connect Gmail (read)** | `gmail.readonly`: read, never send or delete | `token_read.json` | the inbox check, the watcher |
| **Allow sending replies** (optional) | `gmail.send`: send, never read | `token_send.json` | Approve, only |

Each button opens Google's sign-in in a browser tab. Sign in with the test user and click **Allow**.
- The tab opens on the computer that runs the API: Scout is a local app.
- The page waits up to 3 minutes. If you close the tab or wait too long, it says so, and you click the button again.

Once you are connected, the page shows:

- **Connected: d•••@gmail.com**: the read account, masked;
- **Sending allowed**, read from the send token's scopes;
- **connect again on ...**: while the Google app is in *Testing*, Google ends the sign-in after **7 days**. The date
  is the token's save date + 7 days;
- **Disconnect**: tick the box, then click to delete that token file.

You can do the same from the terminal: `python cli.py login --read` and `python cli.py login --send`.

## 4. Check and send

- **Check inbox now** runs one Gmail check and says how many new applications arrived. The watcher on the Inbox page
  does the same every 20 seconds.
- **Really send approved replies** is **off** by default.
  - Off: approved emails are only written to `workspace/outbox/` as `.eml` files.
  - On: they are also emailed, but only to applications that came from Gmail. The sample data is never emailed.
  - The switch lasts until the API restarts. To make sending the default, put `SCOUT_SEND=gmail` in `.env`.

## Privacy

Applications that arrive through Gmail (or are uploaded) are real people's data.
- Scout sends them only to the **local** models (Ollama `llama3.1:8b` and `nomic-embed-text`), never to Gemini.
  The README explains why.
- Each person gets one acknowledgement email with a privacy notice. Replying **WITHDRAW** erases their data.
- After a demo, run `python cli.py purge --live`.

Keep `credentials.json`, `token_read.json` and `token_send.json` out of git (`.gitignore` covers them).
