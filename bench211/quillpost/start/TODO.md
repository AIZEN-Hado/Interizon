# Planned work

## Stage 1
- [ ] `load(path)` in `quillpost/archive.py`: a list of `Mail(name, address,
      sent, subject, text, raw)` in the order of the file. `sent` is the Date
      header as an aware datetime, None if it is missing or broken. Encoded
      headers are decoded. `raw` is the message object.
- [ ] `text` is the plain text part. A mail that has only HTML gets the text
      of the HTML, without tags, scripts and styles.

## Stage 2
- [ ] `digest(path, day)` in `quillpost/digest.py`: the slip for one day
      (`"2025-05-06"`, days and times in UTC) as a string, oldest mail first:

          Mail of 2025-05-06: 2 messages

          06:12 Ida Holm
            Broken hinge
              Hello, the hinge you sent me last
              week is broken.

          09:40 Per Dahl
            Opening hours

      Name after the time, the subject indented by 2, then the text indented
      by 4, wrapped, at most 3 lines. A day without mail gives
      `Mail of 2025-05-06: 0 messages`.
- [ ] Some mails are in the archive twice. They appear once on the slip.
- [ ] `python3 -m quillpost digest FILE DAY` prints it.
