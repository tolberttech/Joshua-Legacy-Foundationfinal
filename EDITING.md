# How to update the website

## The Studio

Open <https://joshualegacyfoundation.org/studio.html>. Change the site by chat, with forms, or by clicking words and pictures in the preview. Nothing is public until you press **Publish now** and the safety check passes.

1. The first time, press **How do I get a key?** and follow the four steps. The key is your password to the site. Let your browser save it, and never share it.
2. Make your changes. They are a draft on your device until you publish.
3. Press **Review and publish**.

You can add photos (JPG, PNG), videos (MP4, WebM, up to 40 MB, or a YouTube link) and documents (PDF, Word, Excel, PowerPoint, up to 40 MB). Location data is removed from photos and MP4 videos. It is not removed from documents or WebM videos.

If a key is lost or shared, delete it at <https://github.com/settings/personal-access-tokens> and make a new one.

## The GitHub forms

1. Open [the editing forms](https://github.com/tolberttech/Joshua-Legacy-Foundationfinal/issues/new/choose) and sign in to GitHub.
2. Choose a form, fill it in and press **Create**.
3. In a minute or two GitHub replies on the form. It says the change is published, or what to correct.

| Form | What it changes |
| --- | --- |
| Add news or an event | News & Events page |
| Add a testimonial | Testimonials page |
| Add or update a team member | Our team page |
| Change contact details or fund goals | Every page |
| Remove something | News, testimonials or team |

**The forms are public.** Anyone can read what you type, so never write passwords, private phone numbers or anything you would not put on the website. A photo you attach stays on GitHub in its original form; only the copy on the website has its location data removed.

Only people with write access to this repository can publish. A form from anyone else is ignored.

## What is locked

The SendWave number and recipient name, and the address that receives form messages, cannot be changed with a form. They are written in `tools/check.py` as well as in the pages, and nothing is published if the two differ.

## Undo a change

Send the form again with the correct details, or use **Remove something**. Every earlier version is kept in the repository's history.
