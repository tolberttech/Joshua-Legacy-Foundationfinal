# How to update the website

## The Studio

Open <https://joshualegacyfoundation.org/studio>. Change the site by chat, with forms, or by clicking words and pictures in the preview. Nothing is public until you press **Publish now** and the safety check passes.

1. The first time on each device, press **How do I get a GitHub code?** and follow the four steps. Paste the code and choose your own password. After that you only need the password.
2. Make your changes. They are a draft on your device until you publish.
3. Press **Review and publish**.

You can add photos (JPG, PNG), videos (MP4, WebM, up to 40 MB, or a YouTube link) and documents (PDF, Word, Excel, PowerPoint, up to 40 MB). Location data is removed from photos and MP4 videos. It is not removed from documents or WebM videos.

### One password for everyone

In the Studio, open **Content**, then **One password for everyone**. Write the five words down and turn it on. After that, anyone with the words can open the Studio on any phone or computer, with nothing to set up.

- The Studio makes the words itself. A password that a person chooses can be guessed, and this one protects the whole site.
- When the GitHub code expires, sign in with a new one, open the same screen and choose **Put in a new GitHub code, keep the password**.
- To stop someone who knows the password, make a new GitHub code, choose **Change the password**, then delete the old code on GitHub.

### Your own password on one device

To change your password, open **Content**, then **My password**. If you forget it, or the GitHub code expires, press **I forgot it, or I have a new GitHub code**.

If a device is lost, or someone sees the code or password, delete the code at <https://github.com/settings/personal-access-tokens> and make a new one. That locks every device that used it.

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

In the [Studio](https://joshualegacyfoundation.org/studio), write **undo** to the assistant or press **Undo this** after a change. If the change is already on the website, open **Content**, then **Undo the last published change**. The earlier words and pictures go back in the draft, and you publish them again. You do not need the old photo.

With the forms, send the form again with the correct details, or use **Remove something**. Every earlier version is kept in the repository's history.
