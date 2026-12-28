# Siri and Google Assistant

Short answer: yes, with shortcuts. No, not as a true built in
voice app. That part needs native phone apps, and this guide says
exactly where the line is.

## The links Siri and Google use

Replace `YOUR-AANVI` with your own Aanvi address. PROFILE also
shows these links ready to copy for the address you are on.

| Link | What happens |
| --- | --- |
| `https://YOUR-AANVI/?talk=1` | Opens Aanvi ready to talk. Tap Start talking once. |
| `https://YOUR-AANVI/?brief=1` | Opens TODAY and reads your daily brief. |
| `https://YOUR-AANVI/?speak=1&ask=daily%20brief` | Asks one thing and speaks the answer. |
| `https://YOUR-AANVI/?open=study` | Opens one module. Use any module name in small letters. |

Log in to your profile in the same browser first. A shortcut
opens your browser, and your browser keeps its own login. If you
made your profile inside the home screen app, log in once in
Safari or Chrome too.

Keep secrets out of ask links. The words sit in the link, so they
can stay in browser history. Anything important still waits for
your OK inside Aanvi.

## Hey Siri, Talk to Aanvi

Apple lets Siri run any shortcut by name. That is the door in.

1. Open PROFILE in Aanvi and copy the Talk link.
2. Open the Shortcuts app and tap plus.
3. Name it `Talk to Aanvi`.
4. Add the action `Open URL` and paste the Talk link.
5. Save. Now say: Hey Siri, Talk to Aanvi.
6. Tap Start talking once. Browsers require that tap before the
   microphone opens. Nobody can skip it from a web page.

Locked phone note: Siri asks you to unlock before opening an
app. That is Apple keeping your phone yours.

Apple guide: https://support.apple.com/en-lb/guide/shortcuts/apd07c25bb38/ios

## Hey Siri, Ask Aanvi

This one takes your words, sends them to Aanvi, and she speaks
the answer back.

1. Open PROFILE in Aanvi and copy the Ask link. It ends with
   `ask=` on purpose.
2. In Shortcuts, make a new shortcut named `Ask Aanvi`.
3. Add `Dictate Text`.
4. Add `URL Encode` and set its input to Dictated Text.
5. Add `Text`. Paste the Ask link, then add the Encoded Text
   variable right after it with no space.
6. Add `Open URL` and set it to the Text from step 5.
7. Save. Say: Hey Siri, Ask Aanvi. Then speak your request.

Try: remind me to call mum tomorrow. Or: what can you do.

## Hey Google, open Aanvi

1. Install Aanvi on the Android phone. TODAY shows the install
   button, or use the Chrome menu and tap Install app.
2. Say: Hey Google, open Aanvi.
3. Tap Talk to Aanvi and speak.

Want your own phrase? Make a Routine with the starter
`Talk to Aanvi` and, if your phone offers it, the custom command
`open Aanvi`. Routine actions vary by phone and country, so if
that action is missing, the open command above is the route.

Google guide: https://support.google.com/assistant/answer/7672035?visit_id=638692125389036472-2376646569&p=household_routine_actions&rd=1&dark=1&sjid=8498655307275554822-NA#zippy=%2Chousehold-routines

## The honest limits

Siri cannot hold a full conversation with a web page. A shortcut
can open Aanvi or pass her one dictated request. A true Siri
conversation needs an iPhone app with App Intents and an Apple
developer account.

Google closed custom conversational voice apps on 13 June 2023,
and Google now lists App Actions as deprecated with no new
integrations. So there is no free way to talk inside Google
Assistant itself today. Opening the installed Aanvi is the real
route. A true Google route needs an Android app.

Sources:
https://developers.google.com/assistant/ca-sunset
https://developers.google.com/assistant/codelabs

## What you get either way

One spoken phrase from your pocket to Aanvi. She opens on your
profile, with your memory, your tasks and your day. Talk or type
from there, in every module.
