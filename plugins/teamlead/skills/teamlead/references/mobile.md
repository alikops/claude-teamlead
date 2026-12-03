# Mobile apps

Read this file if you ship a mobile app next to your own server. The principles (two release
streams, a version header, a minimum-supported-version mechanism, builds from a clean snapshot,
verifying the built artifact) apply to any native client. Parts that depend on a stack are labelled
**Stack: Expo / React Native / iOS** and can be skipped for other stacks.

Everything about acceptance in general (primary and secondary signals, the table "what to verify for
which change") is in `verification.md`. Diagnosis is in `diagnostics.md`. The server release path is
in `release.md`. Shared machine rules for simulators and dev servers are in `git-and-sessions.md`.

## Two release streams

### Why two

**Why.** Once an app is in a store, people keep old versions for weeks, and nothing forces them to
update. A server that is changed freely would break those people; an app that is released on every
commit would wait for store review on every commit.

**How it works.** Two streams with different rhythms:
- **Server and content** (prompts, texts, prices of in-app items, server-side calculations): often, on the
  normal path (staging, validator, deploy; see `release.md`). The app does not contain them, so they
  do not wait for a review.
- **The app**: in versions. Changes accumulate on a mobile branch. A version goes: build to the beta
  channel, testers, the full end-to-end circle, store review, phased release (which can be paused).
  The owner sets the rhythm; the coordinator assembles the list of what is in a version.
- A feature with a new screen: the server goes first, silently; the app version comes after.
- The server must work with every supported app version. The next sections say how.

**What it leads to.** The server does not wait for a review. Cost: two queues, and the server carries
compatibility duty.

**How to verify.** A request with an old client's version header still returns the shape that old
client expects (below).

### The server only adds fields

**Why.** An old build lives for weeks. Removing, renaming, or changing the type or meaning of a field
that a released version reads breaks real people.

**How it works.**
- Fields of responses are only added. A new field is optional; an old build simply does not see it.
- To change a meaning, add a new field and keep the old one.
- A client that wants an enum from the server reads it as a string and narrows it in its model.

**What it leads to.** The server can evolve without a forced update. Cost: dead fields stay until the
last version that reads them is out of support.

**How to verify.** Contract tests run against the response the **last released** app version
expects, not only against the current development branch. The test is executable; a statement in a
document that "contract tests also run against the last release" is not a check until someone wrote
the test.

### Unknown server values degrade only their own element

**Why.** A new refusal reason from the server hid a whole card in the app, because the client treated
an unknown value as an error for the screen. After release, old clients live for weeks, and this
behaviour would forbid the server ever to add a value.

**How it works.** In the client, an unknown reason or code switches off only its own button or row.
The whole screen hides only on an unknown `state` or `error` at the top level. Write a test: unknown
reason leads to the card present and the button absent.

**What it leads to.** The server may add values safely. **How to verify.** Feed an unknown value in a
test, and by hand on a build pointed at a local server that returns one.

### Client version in every request

**Why.** Without it the server cannot tell an old build from a new one, so it can neither shape
responses nor decide whom to ask to update.

**How it works.** Every request carries a client header such as `<Product>-Client: ios/<version>`
(name it as you like; keep the format). The server logs it and may branch on it.

**How to verify.** `curl -H 'X-Product-Client: ios/1.0.0' <endpoint>` returns the old-format response.

### The minimum-supported-version mechanism must exist before the first submission

**Why.** Without a "please update" path, compatibility can never be broken: every old build stays
supported forever. That mechanism cannot be added later for builds already in the wild; they do not
contain the code that reads it.

**How it works.** Before the first store submission, build into the app: the server returns a
minimum supported version (or a flag); the client compares its own version and shows a blocking
screen with a link to the store when it is lower. Define the policy (how long a version is
supported) and the default (nobody is blocked).

**What it leads to.** The option to retire old versions. Cost: one screen and one server field, built
before they are needed.

**How to verify.** Set the minimum above the build's version on a staging server: the app shows the
update screen. Set it equal: it does not.

### The emergency path

**Why.** A bad server release is easy to revert; a bad app release is not.

**How it works.** Server: roll back (`release.md`) or flip a flag. App: a separate small version with
a request for expedited review. Ordinary fixes do not use this path.

### Quiet-hours server deploys

When the user count grows, release the server in quiet hours; a restart is seconds of
unavailability. See `release.md`.

## Building the app

### Builds come from a clean snapshot, and the artifact is checked before upload

**Why.** A build made from the working tree picks up developer settings: a local environment file
with a dev API host or a test key in the bundle. A build with "success" status was uploaded to the
beta channel without in-app purchases because the command given to the owner omitted a key and a
flag, three times. Another build failed to produce a push token because simulator builds signed
without entitlements produced empty ones, although everything "built".

**How it works.** The build script:
1. takes a commit (`--ref`), makes a snapshot in a separate detached worktree outside the repository
   (the bundler may read files above the app's folder), and refuses if the snapshot contains a local
   environment file;
2. sets the build environment explicitly and the same for every step, and tells the toolchain not to
   read dot-env files, so no local file's values can enter the bundle;
3. validates the store's public key prefix before doing anything (print "set", never the value);
4. runs install, prebuild, pods, archive as logged steps;
5. checks the artifact **by its content**: identifier, version, build number; the production API host
   is present in the bundle; the dev host and test store keys (by mask) are absent; values from the
   local environment file are absent; entitlements (push environment is production, debuggable flag
   off, team matches);
6. exports the installable package and re-runs the checks on it;
7. uploads only if no check failed. A repeated build number is refused, because an uploaded number is
   unique;
8. offers an `--unsigned` mode that runs the configuration checks without signing.

A build with real keys is started by the owner with the full command (`read -rs KEY && export KEY &&
build.sh --upload --ref <sha>`), and a child session never runs it. If an upload fails on the store's
CDN, retry only the **export** of the same archive with the same build number, with the owner's word
in the session that does it.

**What it leads to.** What is uploaded is what the commit contains. Cost: a few minutes of checks and
a fresh dependency install.

**How to verify.** Break one input on purpose (a dev host in the environment): a check fails and the
upload does not run.

### "Build Succeeded" is not a signal

**Why.** A fresh Expo SDK on a new Xcode produced a green build, and the app crashed at launch
(missing support for the scene lifecycle). Separately, a simulator build without signing exited
cleanly with empty entitlements and no push token was ever issued.

**How it works.** The primary signal for a build is the app launched on a simulator or device, the
first screen opened, and the end-to-end scenario passed. After building, read the entitlements
(`codesign -d --entitlements -`) and not just the exit code. When only secondary signals ran, say
"validation partial" (`verification.md`).

**How to verify.** Launch the build you made. Open a screen.

### Stack: Expo / React Native / iOS: building and tooling

- Fast-moving platforms (Expo, mobile OSes, cloud SDKs): read the version from the manifest and the
  documentation for that version; do not trust memory.
- Install dependencies with the tool that picks compatible versions (`npx expo install`, not
  `npm add`). Prefer what the project already has or the platform recommends.
- Never edit generated output (native directories under managed workflows, code generators). Edit the
  source: config, plugin, schema. Prebuild on a version change recreates the native folder; a cold
  build may take over ten minutes. Do not run the test runner in parallel with the native build; it
  produces false timeouts.
- A simulator build without a certificate: build with `CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO`
  and install with `simctl`. Real sign-in with the platform's identity provider and real push cannot
  be verified on a simulator, only on a device.
- Dev builds are ad hoc builds from the command line; store builds come from the script above.
- Install tools into the home directory (portable installs and wrappers) when you have no
  administrator rights; report what and where, and how to remove it.

## Verifying the app

### Run it, then run the whole circle through the human path

**Why.** A test that deep-links into the middle of the app does not catch a navigation reset when
the user comes back by the tab bar. Another end-to-end flow was green for its author and red for the
team because a banner shifted an element.

**How it works.**
- An end-to-end scenario starts at the first screen and moves through the navigation like a person.
  A new test for a "return to the screen" case starts at the root.
- The "full circle" (splash, onboarding, home, the main list, sign-in, a purchase against a fake store,
  the main content screen, chat, sign-out) is run in parts, and its exit code and the runner's final summary are
  read, not the tail of a still-running process. A tail of a running job was once taken for "five
  passes" and the control failed on the next step.
- A script that signs in passes the password through the environment only, never prints it, and on
  exit scrubs the secret from the run's artifacts (and the tool's own copy of them, including a
  JSON-escaped variant). Remove the directory if any trace remains.
- Typing into a simulator goes through the UI test tool (clear text first, then input); the
  automation channel's typing lagged and doubled characters. Select elements by `testID`. After a
  scroll the first tap is lost (it stops the inertia); give it a short duration. A launch followed
  immediately by opening a URL races and crashes.
- A new test must fail on the code without your change. "Fails without the fix" is claimed only after
  running the test against the parent commit (see `verification.md`).

**How to verify.** The runner's final line and exit code 0. A sign-in run leaves no password in the
output directory (`grep` for the test secret).

### Layouts are accepted by screenshots at the largest system font

**Why.** A card collapsed at the maximum accessibility text size. 167 layout tests passed; only a
simulator screenshot showed it.

**How it works.** Take screenshots at the maximum text size on both a small and a large screen height.
State a layout rule as an invariant, not as a minimum.

### Measure animation and gesture behaviour; do not compute it

**Why.** A reviewer computed a decay time from an exponential and got tens of seconds; measured on a
simulator it was about a second (the library's decay is not exponential). A mocked animation library
computes nothing.

**How it works.** For animation and gesture behaviour, measure on a simulator or device. A mock is
not evidence. Keep gesture state on the UI thread (a worklet and a shared value; attach the detector
to a stationary wrapper); reading a shared value right after writing it from the JS thread returns
the old value, and a zoom flickered because of it.

### Stack: Expo / React Native: other lessons that generalise

- A mock of a native module repeats its real side effects. A subscription to a push-token event
  started registration on every event, and the OS fires that event on every token read: an endless
  loop of native calls in a store build, invisible in jest because the mock never echoed the event.
  Read the module's native source for what it emits and teach the mock the same.
- Fresh fixtures hide cache bugs. A state set during render from a date in a response restored from
  disk produced a loop on first open each day. Use a test with yesterday's cached responses and
  different keys; take server dates only from responses of the device's current day.
- Tests that depend on "today" use an explicit as-of date. A test that pinned the current period
  failed by itself when the period ended.
- A route change with `replace` from a full-screen modal to a card screen behaves differently in a
  development build than with the release presentation. Check modal transitions on the presentation
  that ships.
- A nested `Text` inside a project text component inherits its size and colour. Use the bare
  framework `Text` inside a paragraph and test that nested nodes carry no font size or colour.
- A change in the app's API layer: write the path as a literal at the call site; server-side guard
  tests that read the file verbatim break on a path built from a variable. Run those guards before
  saying "ready".
- When you cannot tell whether the app runs what you edited: kill the dev server, start it with a
  cleared cache, wait for the bundle line ("Bundled (N modules)"). An override file for the API host
  beats a shell variable; look at where the process actually connects (`lsof -a -p <pid> -iTCP`).
- A client calling a new endpoint on an older neighbouring environment: test with a browser fetch
  that carries the authorization header, so the pre-flight happens. An old server answered 404 to
  the pre-flight and the fetch threw a type error; the branch for "404 means not updated" was
  unreachable and node tests never saw it.

### Check new server behaviour on a simulator without a staging environment

A local stand makes this possible: a server without a database, a synthetic guest account, and a
proxy that strips the new key to imitate the old server. Traps: the tester's token in the keychain
makes the app "signed in" unless swapped; persisted query cache lives in the app's container (delete
it while the app is closed); the language in the client header must match the exact format; changing
the language closes some sheets. Do not call a model or a paid service in tests unless that is what
you are testing, and then once; a stand's test account has a quota and a payment flow can trigger
generation buttons.

### Do not use a stuck simulator

If a new device model on a new Xcode crashes the system UI in a loop, shut it down at once; watch for
crash reports for 30 seconds after boot. Tell the owner before starting something long or visible
(`git-and-sessions.md`).

## Store purchases (stack-independent rules)

- Access is granted by the server's confirmation (`surface-checklists.md`, payments). The client
  never decides entitlement from the store's return alone.
- With a purchase-management SDK such as RevenueCat: `logOut` only after successful account deletion,
  not at sign-out; otherwise "the first account keeps the purchases" breaks. After account deletion,
  release the purchases on the provider's side so a person can register again with the same store
  identity.
- A test key from the provider is accepted only in debug builds; a release build with a test key is
  rejected by the SDK on purpose, and the build script's artifact check refuses such a key by mask.
- Keep different product groups in different offerings (one-time items and subscriptions).
- Do not guess a deferred "ask to buy" state from customer info when two purchases are pending.
- The price shown comes from the store, in the store's currency; do not convert it yourself.
- A rollback of the server must not land on a release that does not know a product already on sale
  in the store; the rollback floor prevents that (`release.md`, "The rollback floor").

## Build machine and cloud sessions

If the only machine that can build the app has no access to production, keep it that way: its tree is
a clone of the mobile branch, it pushes only there, a server-side session merges after the data check
(`data-boundaries.md`) and tests, and it never runs a deploy script. It sees the server's behaviour
only through staging, which a sync script updates after each step that changes the API or screens. A
cloud session (no shell access to your servers) works on a snapshot repository without history; its
results come back as patches applied by a server-side session after the range check. There is no
deploy from the cloud.

Server first, then the shared branch, then the client: a client calling a new endpoint that reached
the integrator before the server did turned the route contract tests red. Before saying "ready", grep
that the needed string is in the stored built bundle.
