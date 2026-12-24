---
name: everything-going-out
description: Puts every scheduled email, social post, blog, podcast and ad on one calendar page with times, and points out clashes, drafts that won't send and empty places. Use when someone posts in more than one place and asks "what's going out this week?", or wants to see their whole content calendar at once.
---

# Everything Going Out

A Claude skill by [xolovetee](https://xolovetee.com/?utm_source=github&utm_medium=readme&utm_campaign=everything-going-out).

Your email tool shows your emails. Your scheduler shows your posts. This shows all of it on one page.

## Set it up (once)

Ask these, all together:

1. Where do you publish? Email, each social app, blog, podcast, video, texts, ads.
2. Which tool schedules each one?
3. Which time zone do you think in?
4. How far ahead do you want to see? Suggest four weeks.

Write the answers in `my-places.md`. In the regular Claude app, files may not carry over to a new chat, so give them this one and the calendar page as downloads.

## Each time

1. **Make a folder called `scheduled`** with one `.csv` for each place. Name each file the way it should show on the calendar, like `Instagram.csv`. Every file has these columns:

   ```
   date,time,title,status,link
   ```

   Write dates like 2027-01-05. Leave `time` empty if there isn't one yet. `status` is `scheduled` or `draft`, and `link` can be empty.
2. **Fill it from the source**, never from memory or an old plan:
   - A connection to the tool, if they have one
   - An export
   - A screenshot of the tool's calendar, if that's all there is. Read the times back to them.
3. **Watch out for these:**
   - **Time zones.** Many tools hand over times in UTC. Turn every one into the owner's time zone, and check one against what the tool shows on screen.
   - **More than one page of results.** Keep going until there are no more.
   - **Drafts.** Set `status` to `draft`, because a draft won't send itself.
   - **Things that repeat or send automatically,** like a weekly email or a welcome series. Add each date.
4. **Make the page,** from this skill's folder:

```
python3 scripts/calendar_page.py scheduled --from 2027-01-04 --days 28 --out calendar.html
```

5. **Compare the counts** with each tool. If the tool says 12 and your file has 10, find the other two before you share it.
6. **Read the LOOK lines** and settle each one.

No Python? Make one table sorted by date and time, with a column for the place.

## Tell them

Start with what needs them, in a few lines:

- What goes out today and tomorrow
- Clashes, and anything with no time
- Drafts that won't send unless someone does something
- Empty days in places they usually post
- **Any place you couldn't read.** Put this first. A missing place looks exactly like an empty one.

## Rules

- **Look only.** Never move, edit, schedule or cancel anything from here. Say what you'd change and wait for a yes.
- **Put the time it was made on the page.** It's right as of then.
- The page has unreleased plans on it, so don't put it anywhere public.
- If they want it every morning and their AI can run on a schedule, offer it and wait for a yes. Read everything fresh each time.
