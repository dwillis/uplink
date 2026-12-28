# Articles checked against page scans

113 checked: 63 corrected, 28 faithful, 22 incomplete.

Written by `src/check_pages.py`. `ready` edits are made by `--apply`; `HELD` edits need a person to look at the scan.

### 1991_03 [1] Hartford's Toxic Front Page

corrected; scans 1, 3

- **applied** (scan 3) Paragraph moved to its printed position
  - stored: "cross-referencing with other files."
  - print: "cross-referencing with other files.\n\nOver the past six months, The Hartford Courant's environmental reporter, Dan Jones, and I have produced several front page stories and a bunch of others by using TRI. At this point, I think we've just started to appreciate the possibilities."

- **applied** (scan 3) Two paragraphs out of order; reinserted elsewhere
  - stored: "For data entry, we used an inexpensive, off the shelf software called Powerbase. It has a great function key for repeating duplicate fields in records, and it was small enough to fit on a single diskette and still leave half the diskette open for data.\n\nOver the past six months, The Hartford Courant's environmental reporter, Dan Jones, and I have produced several front page stories and a bunch of others by using TRI. At this point, I think we've just started to appreciate the possibilities.\n\n"
  - print: ""

- **applied** (scan 3) Paragraph moved to its printed position
  - stored: "more detailed information that we didn't have time to type in."
  - print: "more detailed information that we didn't have time to type in.\n\nFor data entry, we used an inexpensive, off the shelf software called Powerbase. It has a great function key for repeating duplicate fields in records, and it was small enough to fit on a single diskette and still leave half the diskette open for data."

### 1991_06 [0] The Safe and the Sorry, Working in Ohio

corrected; scans 1, 2

- **applied** (scan 2) Paragraph out of order; printed here
  - stored: "However, the agency sent boxes"
  - print: "Later, I asked for the 1.8 million record national database. OSHA's response to the newspaper's request was that it would not hand over the tapes because the newspaper might come to conclusions different than OSHA's.\n\nHowever, the agency sent boxes"

- **applied** (scan 2) Start of sentence missing
  - stored: "software to read the tape.\n\nOSHA investigations with"
  - print: "software to read the tape.\n\nThe computer records sketch the findings of OSHA investigations with"

- **HELD: the text to find does not occur exactly once** (scan 2) Misplaced paragraph; moved to printed position
  - stored: "Later, I asked for the 1.8 million record national database. OSHA's response to the newspaper's request was that it would not hand over the tapes because the newspaper might come to conclusions different than OSHA's.\n\n"
  - print: ""

- **applied** (scan 2) Repeated sentence, not printed here
  - stored: "The computer records sketch the findings of OSHA investigations with information such as company names, types of violations and amounts of fines.\n\n"
  - print: ""

### 1992_04 [1] MO Education Department releases test scores to MICAR

corrected; scans 1, 4

Not recoverable: Scan 1: a punch hole hides the start of the word before "threatened to require effort"; only "...ment" is visible. It is read as "movement", which matches the word misplaced in the stored text. The start of the line above ("wrongfully imprisoned") is also partly obscured.

- **applied** (scan 1) Words transposed
  - stored: "at least until continued effort threatened to require movement."
  - print: "at least until continued movement threatened to require effort."

- **applied** (scan 1) Dropped ellipsis
  - stored: "a director of data providing data."
  - print: "a director of data...providing data."

### 1992_07 [6] Tech Tips

corrected; scans 5

- **applied** (scan 5) "a" not in print
  - stored: "using a NineTrack Express"
  - print: "using NineTrack Express"

### 1993_01 [0] Read this before scanning text

corrected; scans 1, 2

Not recoverable: On scan 2, a punch-hole mark partly hides a few letters near the end ("quality of", "had", "gone"); the stored wording fits what is visible and was left alone.

- **applied** (scan 1) Passage out of order; belongs here
  - stored: "This is a very time-consuming process."
  - print: "Among our problems:\n\nOn many pages, the Government Printing Office had not printed the type square on the page. The software has a tolerance of about 5 percent skew, anything more than that requires an operator to manually place the page in the machine. This is a very time-consuming process."

- **applied** (scan 1) Remove misplaced passage, moved earlier
  - stored: "Among our problems:\n\nOn many pages, the Government Printing Office had not printed the type square on the page. The software has a tolerance of about 5 percent skew. anything more than that requires an operator to manually place the page in the machine.\n\nThe result:"
  - print: "The result:"

- **applied** (scan 1) Numeral 1 misread as letter I
  - stored: "7's appeared as I's"
  - print: "7's appeared as 1's"

### 1993_04 [3] The National Law Journal uncovers injustice in environmental cleanup

corrected; scans 4

Not recoverable: In the restored paragraph beginning "Again, the NLJ reporters", a punch hole partly hides three words at the right margin. "low-level", "retrieved data" and "computer" are read from the visible letters and context.

- **applied** (scan 4) Repeated sentence misplaced at start
  - stored: "Fortunately, one regional EPA officer was very cooperative and agreed to produce a national Superfund diskette for the NLJ reporter at no charge. It's no surprise that"
  - print: "It's no surprise that"

- **applied** (scan 4) Missing quoted sentence
  - stored: "the data we needed,' Lavelle explained."
  - print: "the data we needed,' Lavelle explained. 'We used the FOIA process to open another door.'"

- **applied** (scan 4) Missing paragraph
  - stored: "on our personal computers for $2,000.'"
  - print: "on our personal computers for $2,000.'\n\nAgain, the NLJ reporters were denied civil case data from the EPA. However, through a low-level judge, the NLJ reporters located and retrieved data on every civil case filed since 1972 on two computer disks through the Department of Commerce and the National Technical Information Service."

### 1993_08 [2] Programming? As easy as SQL

corrected; scans 3, 6

- **applied** (scan 3) Dropped asterisk in SQL code
  - stored: "SELECT FROM BidRiggers"
  - print: "SELECT * FROM BidRiggers"

- **applied** (scan 6) Variable misread: l for I
  - stored: "Skiplnt = 500"
  - print: "SkipInt = 500"

- **applied** (scan 6) Garbled quotation marks in code
  - stored: "SourceDB = u 29 &&"
  - print: "SourceDB = \" \" &&"

- **applied** (scan 6) Garbled quotation marks in code
  - stored: "TargetDB = u 29 &&"
  - print: "TargetDB = \" \" &&"

- **applied** (scan 6) Comment and command lines run together
  - stored: "make an empty copy of the source DB copy structure to trim (TargetDB)"
  - print: "make an empty copy of the source DB\ncopy structure to trim (TargetDB)"

- **applied** (scan 6) Lines run together; variable misread
  - stored: "now put the extracted records in it copy to (TargetDB) for mod( recno(), Skiplnt ) = 0"
  - print: "now put the extracted records in it\ncopy to (TargetDB) for mod( recno(), SkipInt ) = 0"

### 1995_02 [2] Looking for haystacks in data

incomplete; scans 1

Not recoverable: The article is "Continued on page two" after "we nearly neglected to run a list of", but printed page 2 is not among the scans (they go from page 1 to page 4; page 3 is also absent). The rest of the article cannot be supplied.

- **applied** (scan 1) Dropped word "real"
  - stored: "a sample of recent estate sales"
  - print: "a sample of recent real estate sales"

### 1995_04 [2] What's affecting test scores?

incomplete; scans 1

Not recoverable: The article breaks off mid-sentence after "test scores, drop-out rates, enrollment," with "Continued on page six". Printed page 6 is not among the scans (they go from printed page 5 to the back page), so the rest of the article is missing.

- **applied** (scan 1) Print has comma; sentence continues
  - stored: "drop-out rates, enrollment."
  - print: "drop-out rates, enrollment,"

### 1995_07 [2] Paying the bills

incomplete; scans 1

Not recoverable: The article breaks off mid-word at "pushing a par-" with "Continued on page six". Printed page 6 is not among the scans (only printed pages 1, 5, 7 and 8 are), so the rest of the article cannot be supplied.

### 1995_10 [17] Join NICAR on the Internet

corrected; scans 8

Not recoverable: The right edge of the column is slightly clipped on scan 8, cutting the last letters of "talk", "to", "the", "IRE" and "first"; the words are still identifiable from what remains.

- **applied** (scan 8) Dropped "to" and sentence-ending period
  - stored: "E-mail listserv@mizzou1.missouri.edu In the message"
  - print: "E-mail to listserv@mizzou1.missouri.edu. In the message"

- **applied** (scan 8) Letter l misread as digit 1
  - stored: "nicar-1"
  - print: "nicar-l"

- **applied** (scan 8) Letter l misread as digit 1
  - stored: "ire-1"
  - print: "ire-l"

### 1995_11 [9] Beyond OSHA

corrected; scans 4

Not recoverable: The right edge of the second column on scan 4 is cut off, so the last letters or short words of many lines cannot be checked; the stored text fits what is visible and was left alone there.

- **applied** (scan 4) Name printed as one word
  - stored: "Data Times"
  - print: "DataTimes"

- **applied** (scan 4) Garbled e-mail address
  - stored: ":656776@showme.missouri.edu"
  - print: "c656776@showme.missouri.edu"

### 1995_12 [0] Hitching a free ride

incomplete; scans 1, 4

Not recoverable: The right edge of scan 4 is cut off, clipping line ends in the second column from "Gathering 990s" on. Words with only the last letters lost were completed where the reading was clear (data, you, copies, let, to, the, form, Borowski, IRS, completed, realize, 990). Marked [cut off] where the lost text cannot be read: two places in the blank-forms web address (after "http:" and after "bureaus/ir"); after "weren't that careful"; after "Each 990"; after "has a cos"; after "They are not"; after "a cost involv"; the end of the closing quote after "in mind"; the last digits of Jo Craven's phone number; and the end of the e-mail address.

- **applied** (scan 4) Missing continuation from page four
  - stored: "is impossible to calculate, the magazine concluded."
  - print: "is impossible to calculate, the magazine concluded.\n\nIn 1913, when income tax began, nonprofits were born. Since then, Loeb, Pound and Cohen reported, Congress has recognized 24 categories of tax-exempt organizations, besides charities. Covered are professional and trade groups that promote the welfare of their members, colleges, health-care providers, retirement funds, real-estate boards, credit unions, civic leagues, and more.\n\nInquirer's analysis\n\nPhiladelphia Inquirer reporters Gilbert Gaul and Neill Borowski were the first reporters to analyze nonprofits as a whole sector. The result was a seven-part series published in 1993, which became a book called \"Free Ride.\"\n\nGaul and Borowski spent two years poring over federal budgets, tax returns and federal and state economic statistics. They went through 50 years of economic data to track the growth of nonprofits. And they examined 6,000 organizations picked from the IRS' master list of nonprofits.\n\nTheir selections included the nation's largest nonprofits (those with revenues and assets valued at $10 million), those of regional interest to their readers and others, such as the NFL, that were \"just plain interesting.\"\n\n'Grow your own'\n\nGaul and Borowski gathered paper 990 forms, which nonprofits are required to file with the IRS, and built numerous spreadsheets and databases.\n\n\"I call it 'grow your own,'\" Borowski said.\n\nBut, several years later, Loeb found the quickest way to get data is to download it from the IRS bulletin board.\n\n\"It's free, but you have to dial it directly,\" Loeb said. \"The IRS data is in seven files, one for each region of the country, and someone doing their own city can get their own region zipped in ascii.\"\n\nIt took two to three hours to download one region, Loeb said.\n\n\"It's very basic data: assets, their most recent year of income, name and address, category of nonprofit, their three chief interests - what they support,\" Loeb said. \"I would say it's some of the cleannest data I have seen. The queries were very simple, sorting by category and adding up; summing total for assets and incomes.\"\n\nGathering 990s\n\nLike the Inquirer reporters, Loeb, Pound and Cohen also spent time collecting 990s from the nonprofits. They all found that getting that data can be a little tricky.\n\n\"The rule is the nonprofits have to allow you to read the three most recent years of their 990s,\" Borowski said. \"They don't have to make copies for you. They don't have to do anything but let you see them and copy them down.\"\n\nBoth Loeb and Borowski said the best way to deal with this is to take blank 990 forms to the organizations you are interested in.\n\n\"Simply take that copy in and fill out the form based on the way they filled it out,\" Borowski said. Blank 990s can be obtained from the IRS or from the IRS web site at http:[cut off]www.ustreas.gov/treasury/bureaus/ir[cut off]fwforms.html. You also need to download the Adobe Acrobat reader to open the forms.\n\nBorowski cautioned reporters to view completed 990s skeptically. \"You have to realize that some organizations clearly did not take the forms very seriously and weren't that careful [cut off] the way they filed them,\" he said. \"Each 990 [cut off] a mystery, and you have to unravel it.\"\n\nBut the result is worth the trouble.\n\n\"Every tax exempt organization has a cos[cut off] the taxpayer,\" Borowski said. \"They are not [cut off] benefiting the public; there is a cost involv[cut off] You have to read the form with that in mind[cut off]\n\nJo Craven can be reached at (314) 882-06[cut off] or send e-mail to c655034@mizzoul.ed[cut off]"

### 1995_12 [2] Legal griefs

corrected; scans 2

Not recoverable: The right edge of the second column on scan 2 is cut off, losing the last few letters of many lines. The stored text fits what is visible there, but the clipped letters cannot be confirmed.

- **applied** (scan 2) Dropped dashes
  - stored: "were designed and applied by courts to strike"
  - print: "were designed - and applied by courts - to strike"

- **applied** (scan 2) Dropped dashes change meaning
  - stored: "could be provided at much less cost to taxpayers, and in a much more usable form on computer tape?"
  - print: "could be provided - at much less cost to taxpayers, and in a much more usable form - on computer tape?"

- **applied** (scan 2) Dropped dashes change meaning
  - stored: "sophisticated at using computers and legal confusion over open records laws to thwart access."
  - print: "sophisticated at using computers - and legal confusion over open records laws - to thwart access."

### 1995_12 [4] From the NICAR library

corrected; scans 3

- **applied** (scan 3) Printed NEW tag missing
  - stored: "FBI Uniform Crime Reports, a detailed"
  - print: "NEW FBI Uniform Crime Reports, a detailed"

- **applied** (scan 4) Page 4 sidebar, not this article
  - stored: "There are several ways to get into the IRS' bulletin board, known as IRIS. You can dial direct with a modem. The phone number is (703) 321-8020. Set your modem to no parity, 8 bits, 1 stop bit. The system runs at a 9600 baud rate. The terminal emulation should be set to ANSI. Set the duplex connection to full. If you see odd graphics, you can turn them off by typing this at a command line:"
  - print: ""

- **applied** (scan 4) Page 4 sidebar, not this article
  - stored: "You can also connect to IRIS via telnet and ftp. The telnet address is fedworld.gov. The ftp address is ftp.fedworld.gov. Indicate at the prompt that you want to hook into IRIS. The logon for the public is \"anonymous.\" The password is your e-mail address. The IRS keeps the site running 24 hours a day, seven days a week. The systems operator is at (202) 874-0277. Once you're in the system, there are instructions on how to use it."
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "In 1913, when income tax began, nonprofits were born. Since then, Loeb, Pound and Cohen reported, Congress has recognized 24 categories of tax-exempt organizations, besides charities. Covered are professional and trade groups that promote the welfare of their members, colleges, health-care providers, retirement funds, real-estate boards, credit unions, civic leagues, and more."
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "Inquirer's analysis"
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "Philadelphia Inquirer reporters Gilbert Gaul and Neill Borowski were the first reporters to analyze nonprofits as a whole sector. The result was a seven-part series published in 1993, which became a book called \"Free Ride.\""
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "Gaul and Borowski spent two years poring over federal budgets, tax returns and federal and state economic statistics. They went through 50 years of economic data to track the growth of nonprofits. And they examined 6,000 organizations picked from the IRS' master list of nonprofits."
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "Their selections included the nation's largest nonprofits (those with revenues and assets valued at $10 million), those of regional interest to their readers and others, such as the NFL, that were \"just plain interesting.\""
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "'Grow your own'"
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "Gaul and Borowski gathered paper 990 forms, which nonprofits are required to file with the IRS, and built numerous spreadsheets and databases."
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "\"I call it 'grow your own,'\" Borowski said. But, several years later, Loeb found the quickest way to get data is to download it from the IRS bulletin board."
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "\"It's free, but you have to dial it directly,\" Loeb said. \"The IRS data is in seven files, one for each region of the country, and someone doing their own city can get their own region zipped in ascii.\""
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "It took two to three hours to download one region, Loeb said."
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "\"It's very basic data: assets, their most recent year of income, name and address, category of nonprofit, their three chief interests - what they support,\" Loeb said. \"I would say it's some of the cleanest data I have seen. The queries were very simple, sorting by category and adding up; summing total for assets and incomes.\""
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "Gathering 990s"
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "Like the Inquirer reporters, Loeb, Pound and Cohen also spent time collecting 990s from the nonprofits. They all found that getting that data can be a little tricky."
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "\"The rule is the nonprofits have to allow you to read the three most recent years of their 990s,\" Borowski said. \"They don't have to make copies for you. They don't have to do anything but let you see them and copy them down.\""
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "Both Loeb and Borowski said the best way to deal with this is to take blank 990 forms to the organizations you are interested in."
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "\"Simply take that copy in and fill out the form based on the way they filled it out,\" Borowski said. Blank 990s can be obtained from the IRS or from the IRS web site at http://www.ustreas.gov/treasury/bureaus/irs/fwforms.html. You also need to download the Adobe Acrobat reader to open the forms."
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "Borowski cautioned reporters to view completed 990s skeptically. \"You have to realize that some organizations clearly did not take the forms very seriously and weren't that careful in the way they filed them,\" he said. \"Each 990 is a mystery, and you have to unravel it.\""
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "But the result is worth the trouble."
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "\"Every tax exempt organization has a cost to the taxpayer,\" Borowski said. \"They are not benefiting the public; there is a cost involved. You have to read the form with that in mind.\""
  - print: ""

- **applied** (scan 4) Belongs to Hitching a free ride
  - stored: "Jo Craven can be reached at (314) 882-0684 or send e-mail to c6.55034@mizzoul.edu"
  - print: ""

### 1996_02 [13] The ABCs of CAR

corrected; scans 9

- **applied** (scan 9) Dropped dashes
  - stored: "by Brant Houston specifically written for the beginner is a concise"
  - print: "by Brant Houston - specifically written for the beginner - is a concise"

- **applied** (scan 9) List intro printed before this item
  - stored: "The text helps students locate"
  - print: "Other feature includes:\n\nThe text helps students locate"

- **applied** (scan 9) List intro out of order
  - stored: "explains how to detect flaws. Other feature includes: Includes numerous"
  - print: "explains how to detect flaws.\n\nIncludes numerous"

### 1996_08 [0] Getting down to business

corrected; scans 1, 2, 4

- **applied** (scan 2) Missing cross-reference
  - stored: "beer tariffs for the Journal of Commerce."
  - print: "beer tariffs for the Journal of Commerce (See story on page five)."

- **applied** (scan 2) Missing cross-reference
  - stored: "publicly traded companies worth probing."
  - print: "publicly traded companies worth probing (See story on page one)."

- **applied** (scan 4) Missing closing credit and contact note
  - stored: "used the same technique when one grocery store chain bought another."
  - print: "used the same technique when one grocery store chain bought another.\n\nAndy Lehren of NICAR, Heather Newman of The Tennessean, Ron Campbell of The (Orange County) Register and Wendell Cochran of American University contributed to this story. Neil Reisner can be reached by e-mail at neil@nicar.org"

### 1996_10 [12] Excel tip: flipping data

corrected; scans 9

- **applied** (scan 9) Garbled place name
  - stored: "White Plans, N.Y."
  - print: "White Plains, N.Y."

- **applied** (scan 9) Menu name printed with ellipsis
  - stored: "\"Paste Special,\" and"
  - print: "\"Paste Special...\" and"

### 1996_11 [1] Ready, aim, FOIA

corrected; scans 1, 2

- **applied** (scan 1) Byline affiliation run into text
  - stored: "Freedom of Information Center The Freedom of Information Center has donned"
  - print: "The Freedom of Information Center has donned"

- **applied** (scan 1) Dropped dashes
  - stored: "electronic access particularly on the state level is as difficult"
  - print: "electronic access - particularly on the state level - is as difficult"

- **applied** (scan 1) Missing parenthetical
  - stored: "information from the federal government. Throughout"
  - print: "information from the federal government (See related story on this page).\n\nThroughout"

### 1996_11 [2] Electronic FOIA Amendments get mixed review

corrected; scans 1, 2

- **applied** (scan 1) Missing word and dash
  - stored: "That whether electronic information is accessible - has"
  - print: "That issue - whether electronic information is accessible - has"

- **applied** (scan 2) Dropped dash
  - stored: "some of the changes are flawed including"
  - print: "some of the changes are flawed - including"

### 1996_11 [17] IRE committees always are on the lookout for good volunteers

corrected; scans 11

- **applied** (scan 11) Missing period joins sentences
  - stored: "dmnproj@airmail.net For"
  - print: "dmnproj@airmail.net. For"

### 1996_11 [18] Get your training

corrected; scans 14

- **applied** (scan 14) Colon not in print
  - stored: "Learn to transfer data: from government"
  - print: "Learn to transfer data from government"

- **applied** (scan 14) Dropped dash
  - stored: "Washington Post Dec. 9-10"
  - print: "Washington Post - Dec. 9-10"

- **applied** (scan 14) Dropped dash
  - stored: "on-line databases but you'll"
  - print: "on-line databases - but you'll"

- **applied** (scan 14) Missing final sentence
  - stored: "author of \"The New Precision Journalism.\""
  - print: "author of \"The New Precision Journalism.\" The seminar is held in Chapel Hill."

### 1997_03 [4] CAR assists sports writers

corrected; scans 3, 4

- **applied** (scan 3) Paragraph out of order; belongs here
  - stored: "complacency on the part of the reporter."
  - print: "complacency on the part of the reporter.\n\nWitosky said he looks at the releases, but treats them with a grain of salt."

- **applied** (scan 3) Remove misplaced paragraph, moved earlier
  - stored: "Witosky said he looks at the releases, but treats them with a grain of salt.\n\nInstead, Witosky often"
  - print: "Instead, Witosky often"

- **applied** (scan 3) Remove misplaced paragraph, moved later
  - stored: "Witosky said entering play-by-play is one of the easiest projects for beginning CAR reporters in that it involves simple data entry and requires no database requests. Plus, it can produce useful information every day.\n\nHe then plugs"
  - print: "He then plugs"

- **applied** (scan 3) Paragraph out of order; belongs here
  - stored: "\"Why shouldn't the reporters who cover them do the same?\""
  - print: "\"Why shouldn't the reporters who cover them do the same?\"\n\nWitosky said entering play-by-play is one of the easiest projects for beginning CAR reporters in that it involves simple data entry and requires no database requests. Plus, it can produce useful information every day."

- **applied** (scan 4) Missing word "he"
  - stored: "run-around, simply invoked"
  - print: "run-around, he simply invoked"

### 1997_05 [0] Disaster on Deadline

corrected; scans 1, 3

- **applied** (scan 1) Dropped opening dash
  - stored: "aviation accidents initiated after Avianca"
  - print: "aviation accidents - initiated after Avianca"

- **applied** (scan 1) Wrong name
  - stored: "recommends Four1 at"
  - print: "recommends Four11 at"

- **applied** (scan 3) Letter l for digit 1 in URL
  - stored: "http://wwwl.drive.net"
  - print: "http://www1.drive.net"

- **applied** (scan 3) Sentences falsely joined; new paragraph in print
  - stored: "its own search engine The National"
  - print: "its own search engine\n\nThe National"

### 1997_07 [1] Papers help start CAR

corrected; scans 1, 3

- **applied** (scan 1) ellipsis in quote dropped
  - stored: "a while ago. I realized"
  - print: "a while ago... I realized"

- **applied** (scan 3) ellipsis in quote dropped
  - stored: "phone calls and faxes. But we've"
  - print: "phone calls and faxes . . . But we've"

- **applied** (scan 3) ellipsis in quote dropped
  - stored: "in the past seven years. Information"
  - print: "in the past seven years . . . Information"

### 1998_04 [5] FoxPro to Access and back again

corrected; scans 7, 8

- **applied** (scan 7) Dropped word "a"
  - stored: "can be simpler way"
  - print: "can be a simpler way"

- **applied** (scan 7) Dropped word "I'm"
  - stored: "\"Still resisting,\" said"
  - print: "\"I'm still resisting,\" said"

### 1998_06 [9] Boolean Logic Primer

corrected; scans 12

- **applied** (scan 12) Columns jumbled; "(results must" missing twice
  - stored: "OR broadens the results AND narrows the results NOT narrows the results\n\ncontain at least one item)* contain all items) (results must contain A & B but no C's)"
  - print: "OR broadens the results (results must contain at least one item)*\n\nAND narrows the results (results must contain all items)\n\nNOT narrows the results (results must contain A & B but no C's)"

### 1998_10 [0] CAR-covered planet

corrected; scans 1, 2, 3

- **applied** (scan 1) dropped dash
  - stored: "better learn CAR or face"
  - print: "better learn CAR - or face"

- **applied** (scan 1) missing word
  - stored: "Environmental Journalists' mailing and found"
  - print: "Environmental Journalists' mailing list and found"

- **applied** (scan 2) dropped closing dash
  - stored: "hurt by the leak claimed"
  - print: "hurt by the leak - claimed"

- **applied** (scan 2) garbled Web address
  - stored: "http://www.epa.gouldoos/ERNSI"
  - print: "http://www.epa.gov/docs/ERNS/"

- **applied** (scan 3) missing words and dashes
  - stored: "not up given time a big project"
  - print: "not up to - or given time for - a big project"

### 1998_11 [0] Census preparation

corrected; scans 1, 2, 3, 4

- **applied** (scan 2) dropped dash
  - stored: "check more than one race up to all five!"
  - print: "check more than one race - up to all five!"

- **applied** (scan 3) dropped dash
  - stored: "two age groups total and voting-age total"
  - print: "two age groups - total and voting-age total"

- **applied** (scan 3) reworded; print has bulleted list
  - stored: "But if area includes significant number of minority residents, you might want to do local stories as the sampling issue plays out. If your area includes Hispanics, you might look at"
  - print: "But if your area includes a significant number of:\n\nMinority residents, you might want to do local stories as the sampling issue plays out.\n\nHispanics, you might look at"

- **applied** (scan 4) missing subheading
  - stored: "No excuses: We know when"
  - print: "Budget bests\n\nNo excuses: We know when"

- **applied** (scan 4) dropped possessive apostrophe
  - stored: "Bureau of Economic Analysis county personal"
  - print: "Bureau of Economic Analysis' county personal"

- **applied** (scan 4) repeated sentence not printed here; closing notes missing
  - stored: "what might happen to school district lines. The only thing that's certain is confusion and litigation."
  - print: "what might happen to school district lines.\n\nSee Overberg's list of suggested Census Bureau links on page thirteen.\n\nPaul Overberg can be reached by email at poverberg@usatoday.com"

### 1999_01 [7] UPCOMING BOOT CAMPS

corrected; scans 11

- **applied** (scan 11) dropped dash
  - stored: "STATISTICS WORKSHOP MAY 10-13"
  - print: "STATISTICS WORKSHOP - MAY 10-13"

- **applied** (scan 11) dropped dash joins location to sentence
  - stored: "CHAPEL HILL, NC IRE AND NICAR"
  - print: "CHAPEL HILL, NC - IRE AND NICAR"

- **applied** (scan 11) missing period, sentences joined
  - stored: "REPORTING INSTRUCTORS"
  - print: "REPORTING. INSTRUCTORS"

- **applied** (scan 11) punctuation misplaced
  - stored: "SUNDAY MAY 9. (MOTHER'S DAY)"
  - print: "SUNDAY, MAY 9 (MOTHER'S DAY)."

### 1999_01 [12] Using aviation safety documents (#677)

corrected; scans 13, 14

- **applied** (scan 14) wrong e-mail address
  - stored: "bacchido@seattletimes.com"
  - print: "bacohido@seattletimes.com"

### 1999_01 [14] Hidden hazards (#618)

corrected; scans 15

- **applied** (scan 15) missing section heading
  - stored: "Nearly once every hour"
  - print: "TRAINS:\n\nNearly once every hour"

- **applied** (scan 15) missing comma in list
  - stored: "broken wheels inoperative brakes"
  - print: "broken wheels, inoperative brakes"

### 1999_01 [19] Bits, Bytes and Barks

corrected; scans 24

Not recoverable: The page is printed on a heavy speckled background. The name of the college before "College of Syracuse University" is not clearly legible (it looks like "Unca" or "Utica", not "Jaca"), so it was left alone.

- **applied** (scan 24) dropped word
  - stored: "The site, while containing"
  - print: "The new site, while containing"

- **applied** (scan 24) wrong word
  - stored: "IRE Journalism Education Center"
  - print: "IRE Journalism Educators Center"

- **applied** (scan 24) wrong name and address
  - stored: "Deputy Director Jen Bruzzese at jen@ire.org."
  - print: "Deputy Director Len Bruzzese at len@ire.org."

- **applied** (scan 24) missing quotation marks; wrong word
  - stored: "Reporters and editors will identify with this front line experience, said Brant Houston, IRE's executive director. Tom knows how to translate the training into terms news people will understand."
  - print: "\"Reporters and editors will identify with his front-line experience,\" said Brant Houston, IRE's executive director. \"Tom knows how to translate the training into terms news people will understand.\""

- **applied** (scan 24) missing final item
  - stored: "College of Syracuse University."
  - print: "College of Syracuse University.\n\nIRE National Conference\n\nThe Investigative Reporters and Editors National Conference, co-sponsored by The Kansas City Star and KCTV, will be held June 3-6, 1999 in Kansas City. You may also register online or download an early registration form at www.ire.org/resources/conferences/kansascity/index2.html\n\nInformation on other IRE and NICAR national and regional conferences is available at www.ire.org/training/conferences.html"

### 1999_03 [0] Elderly evictions

corrected; scans 1, 2

- **applied** (scan 2) Dropped possessive
  - stored: "The Tribune computer analysis found"
  - print: "The Tribune's computer analysis found"

- **applied** (scan 2) Pull quote repeated in body text
  - stored: "when compared both to each other and to all other homes.\n\nKey questions became obvious: Do large, publicly traded nursing-home corporations take better or worse care of residents than other home operators? What role, if any, does the pursuit of profit play in the equation?\n\nWith that key finding in hand"
  - print: "when compared both to each other and to all other homes.\n\nWith that key finding in hand"

### 1999_03 [12] Bits Bytes and Barks

corrected; scans 16

- **applied** (scan 16) Missing section subhead
  - stored: "Investigative Reporters and Editors has launched"
  - print: "IRE Web site overhaul\n\nInvestigative Reporters and Editors has launched"

- **applied** (scan 16) Dropped word
  - stored: "Suggestions welcome."
  - print: "Suggestions are welcome."

- **applied** (scan 16) Wrong word
  - stored: "practical suggestions to put to use back home"
  - print: "practical suggestions to put into use back home"

- **applied** (scan 16) Missing final section
  - stored: "visit the IRE Web site at www.ire.org"
  - print: "visit the IRE Web site at www.ire.org\n\nIRE National Conference\n\nThe Investigative Reporters and Editors National Conference, co-sponsored by The Kansas City Star and KCTV, will be held June 3-6, 1999 in Kansas City. You may also register online or download an early registration form at www.ire.org/resources/conferences/kansascity/index2.html\n\nInformation on other IRE and NICAR national and regional conferences is available at www.ire.org/training/conferences.html"

### 1999_05 [0] Charting a flood

corrected; scans 1, 3

- **applied** (scan 3) Subheading placed too early
  - stored: "Art and interviews\n\nHaving street names"
  - print: "Having street names"

- **applied** (scan 3) Subheading belongs here in print
  - stored: "The missing piece was"
  - print: "Art and interviews\n\nThe missing piece was"

- **applied** (scan 3) Missing closing contact line
  - stored: "that were damaged by the flood."
  - print: "that were damaged by the flood.\n\nChris Williams can be reached by e-mail at cwilliams@express-news.net"

### 1999_07 [1] Welfare fails

corrected; scans 1, 2

- **applied** (scan 2) Name wrongly split
  - stored: "Auto Trak, a for-pay"
  - print: "AutoTrak, a for-pay"

- **applied** (scan 2) Pull quote inserted in body text
  - stored: "The state's biggest welfare database turned out to be too unwieldy Learning to navigate our way through the data would have taken more time than we had.\n\nWe decided"
  - print: "We decided"

### 1999_07 [2] Kiddie donors

corrected; scans 3, 5

- **applied** (scan 3) Pull quote inserted in body text
  - stored: "The FEC regards student giving as such a potentially serious loophole that it has repeatedly urged Congress to ban donations by minors.\n\nStarting with"
  - print: "Starting with"

### 1999_11 [0] Behind school walls

corrected; scans 1, 2

- **applied** (scan 2) Pull quote inserted into body text
  - stored: "filling out those forms.\n\nAs with most CAR stories, there was more traditional reporting involved here than number-crunching. The whole project took less than a week from the day I popped the floppy disk into my computer.\n\nAll offered insight"
  - print: "filling out those forms.\n\nAll offered insight"

### 1999_11 [3] A few of the stories on school violence at the IRE Resource Center

corrected; scans 3

- **applied** (scan 3) Wrong file number
  - stored: "(File 4883)"
  - print: "(File 14883)"

### 1999_11 [7] Tipsheets available from the IRE Resource Center

corrected; scans 5

- **applied** (scan 5) Dropped word
  - stored: "Paul Adrian, WAVE-TV"
  - print: "Paul Adrian, of WAVE-TV"

- **applied** (scan 5) Dropped word
  - stored: "or rescntr@nicar.org"
  - print: "or e-mail: rescntr@nicar.org"

### 1999_12 [0] In pursuit of data

corrected; scans 1, 2

- **applied** (scan 2) Dropped opening dash
  - stored: "a daily call not two or three daily calls- is not"
  - print: "a daily call - not two or three daily calls - is not"

### 2000_01 [15] Predicting next Pope

corrected; scans 23

- **applied** (scan 23) Missing printed contact line
  - stored: "we can quickly check in on the accurate list of candidates at any point in the future."
  - print: "we can quickly check in on the accurate list of candidates at any point in the future.\n\nDavid Crumm can be reached by e-mail at crumm@freepress.com"

### 2001_01 [10] Tribes and casinos

incomplete; scans 10, 20

Not recoverable: Words are missing at the page jump. Scan 10 ends "the average poverty rate in counties where there are gaming tribes declined only" and the continuation on scan 20 (printed page 22) starts "gaming tribes, the poverty rate increased slightly". The text between, apparently the size of the decline and the start of the sentence on counties without gaming tribes, is not on any scanned page, so the stored "declined only gaming tribes" is left alone.

- **applied** (scan 10) Pull quote repeated in body text
  - stored: "despite the influx of gambling money.\n\nThe analysis found that welfare participation on Indian reservations with casinos grew far less during the 1990s than on other reservations.\n\nBetween 1991 and 1997,"
  - print: "despite the influx of gambling money.\n\nBetween 1991 and 1997,"

- **applied** (scan 20) Missing final paragraph
  - stored: "and provided a cumulative revenue total for each category."
  - print: "and provided a cumulative revenue total for each category.\n\nWe then used the tribal enrollment numbers in the workforce reports from the Bureau of Indian Affairs to calculate the actual number of Indians belonging to tribes in each of the six categories."

### 2001_05 [12] Body parts industry

incomplete; scans 18

Not recoverable: Scan 18 ends with "Continued on page twenty-five" after "our story on FDA's half-hearted enforcement". Printed pages 24 and 25 are not among the scans (scan 23 is printed page 23, scan 24 is printed page 26), so the rest of the article cannot be checked or supplied.

- **applied** (scan 18) Pull quote repeated in body text
  - stored: "through a massive request to the Internal Revenue Service.\n\nCAR played an important role in uncovering the dimensions and practices of the $500 million body parts industry.\n\nOnce we got"
  - print: "through a massive request to the Internal Revenue Service.\n\nOnce we got"

### 2001_07 [0] Dispelling a myth

corrected; scans 1, 20, 22

- **applied** (scan 1) dropped slash and closing dash
  - stored: "(http://www.oregonlive.com/special/oregonian/education) drew"
  - print: "(http://www.oregonlive.com/special/oregonian/education/) - drew"

- **applied** (scan 1) garbled words
  - stored: "and organize in a reader-friendly fashion"
  - print: "and organize it in reader-friendly fashion"

- **applied** (scan 20) missing word
  - stored: "Two of school-by-school test scores"
  - print: "Two years of school-by-school test scores"

- **applied** (scan 20) sentences falsely joined
  - stored: "how it affected their performance - certainly worth inquiring"
  - print: "how it affected their performance. It's certainly worth inquiring"

### 2001_11 [13] More tank stories

corrected; scans 19

- **applied** (scan 19) Wrong e-mail address
  - stored: "imsylwester@publicintegrity.com"
  - print: "msylwester@publicintegrity.com"

### 2001_11 [14] A pet project

corrected; scans 21, 23

- **applied** (scan 21) Dropped closing dash
  - stored: "a Persian cat out of 103"
  - print: "a Persian cat - out of 103"

### 2002_01 [3] Poor airport security

incomplete; scans 1

Not recoverable: The article is marked "continued on page 24", but printed pages 24 and 25 are not among the scans (scan 23 is printed page 23, scan 24 is printed page 26). Everything after "but no hard numbers." is missing.

### 2002_01 [4] CNN's 'Flight Risk'

corrected; scans 2, 4

- **applied** (scan 4) Dropped dash in code description
  - stored: "firearm hand gun"
  - print: "firearm - hand gun"

### 2002_01 [19] Ranking with Excel

corrected; scans 12

- **applied** (scan 12) Missing period joins sentences
  - stored: "CONDITIONAL FORMATTING Select"
  - print: "CONDITIONAL FORMATTING. Select"

- **applied** (scan 12) Dropped ellipsis
  - stored: "the number 9 now select"
  - print: "the number 9 ... now select"

- **applied** (scan 12) Dropped ellipsis
  - stored: "voila everything"
  - print: "voila ... everything"

### 2002_03 [1] Building it from scratch: WTC victim database

incomplete; scans 1

Not recoverable: The article is marked "continued on page 18", but printed page 18 is not among the scans (they go from printed page 17 to 20), so the rest of the article after "draw up a CAR-based plan." is missing.

### 2002_03 [2] Mining workplace data

corrected; scans 1, 16, 17

- **applied** (scan 16) Dropped word in company name
  - stored: "Target and Best - with"
  - print: "Target and Best Buy - with"

### 2002_03 [9] Automating parsing

corrected; scans 11

- **applied** (scan 11) Dropped dot in file extension
  - stored: "NameChop works on dbf and"
  - print: "NameChop works on .dbf and"

- **applied** (scan 11) Missing author contact line
  - stored: "analyzing the data and getting to the story."
  - print: "analyzing the data and getting to the story.\n\nRon Nixon can be reached by e-mail at ron@ire.org"

### 2002_05 [2] Databases highlight tired truckers

incomplete; scans 1

Not recoverable: The article is marked "continued on page 26" on scan 1, but the continuation is not in the scans. Scan 25 is printed page 25, and scan 26 is the unnumbered staff box and mailing panel. All text after "contributed to hundreds of deaths every year." is missing.

### 2002_09 [3] Bits & Bytes New and updated from the Database Library

incomplete; scans 2

Not recoverable: The article is marked "continued on page 4", but printed pages 4 and 5 are not in the scans (scan 3 is printed page 3, scan 4 is printed page 6), so the continuation is missing.

### 2002_11 [9] Access forms help build inspections database

corrected; scans 5, 8

- **applied** (scan 8) Pull quote repeated as body text
  - stored: "The database analysis showed that the state had inspected only 40 percent of the elevators in Missouri."
  - print: ""

### 2003_01 [11] Free stats programs compare hospitals

corrected; scans 8, 9

- **applied** (scan 9) Contact line not printed
  - stored: "high or low mortality rates.\n\nContact Andrea Adams, Missouri School of Journalism"
  - print: "high or low mortality rates."

### 2003_05 [16] readme.txt (priests stories)

corrected; scans 21

- **applied** (scan 23) Belongs to awards article [6]
  - stored: "\n\nCapital News Service (University of Maryland): \"Killer Coasters\" by Kathleen Johnston Jarboe. Jarboe investigated rates of injuries on roller coasters that had been deemed safe by ride inspectors. She used Access and Excel to examine a state database of safety inspections of amusement park rides. (Story No. 19442)"
  - print: ""

- **applied** (scan 23) Belongs to awards article [6]
  - stored: "\n\nCapital News Service (University of Maryland): \"State Salaries\" by Hanah Cho. Cho found that top university officials earned many times the salary of the state's governor and other state officials. She used Access and Excel to analyze spreadsheets of salary information for the highest salaries earned in Maryland. (Story No. 19441)"
  - print: ""

- **applied** (scan 23) Belongs to awards article [6]
  - stored: "\n\nCapital News Service (University of Maryland): \"Foster Shuffle\" by Michelle Krupa. This story investigated cases in which children put into foster care because their parents were accused of sexual abuse wound up back in their homes. Krupa used Access and Excel to examine the federal Adoption and Foster Care Analysis and Reporting System database kept by the National Data Archive on Child Abuse and Neglect. (Story No. 19440)"
  - print: ""

### 2003_07 [6] CAR gives contest winners boost

incomplete; scans 3

Not recoverable: The article breaks off mid-sentence at "highlighting the last decade in the" with "continued on page 22". Printed page 22 is not among the scans (the last scan is printed page 20), so the rest of the Virginian-Pilot entry and everything after it cannot be supplied.

### 2003_09 [4] Breaking news help

corrected; scans 2, 4

- **applied** (scan 4) Underscore dropped from Web address
  - stored: "www.ire.org/inthenews archive."
  - print: "www.ire.org/inthenews_archive."

### 2004_01 [6] Delving into ancestry with SF4 data

corrected; scans 4, 5, 10

- **applied** (scan 5) Pull quote wrongly inserted into body text
  - stored: "Remember that the rules of sampling error apply"
  - print: ""

### 2004_03 [1] Survey helps explain heart attack survival

incomplete; scans 1

Not recoverable: The article is marked "continued on page 10", but printed page 10 (and page 11) is not among the scans. Everything after "reasons they usually said were out of" is missing and cannot be transcribed.

### 2004_03 [18] Curl-ing apart Web documents

incomplete; scans 17

Not recoverable: Printed page 14 (scan 17) ends mid-sentence at "and save it to". Printed page 15 is not among the scans, so the stored ending "a file named lobby_A.txt, lobby_B.txt, and so on through lobby_Z.txt." cannot be checked, and any text after it is missing.

- **applied** (scan 17) Dropped dots in file extensions
  - stored: "pesky ASP or CGI files"
  - print: "pesky .ASP or .CGI files"

- **applied** (scan 17) Hyphen lost from URL; screenshot confirms it
  - stored: "(http://calaccess.ss.ca.gov/Lobbying)"
  - print: "(http://cal-access.ss.ca.gov/Lobbying)"

- **applied** (scan 17) Hyphen lost from URL; screenshot confirms it
  - stored: "is http://calaccess.ss.ca.gov"
  - print: "is http://cal-access.ss.ca.gov"

- **applied** (scan 17) Hyphen lost from URL in code
  - stored: "Curl \"http://calaccess.ss.ca.gov"
  - print: "Curl \"http://cal-access.ss.ca.gov"

- **applied** (scan 17) Option is lowercase in print; case matters
  - stored: "-O \"lobby_#1.txt\""
  - print: "-o \"lobby_#1.txt\""

### 2004_05 [5] Sex offenders

corrected; scans 2, 4

- **applied** (scan 4) Missing final paragraph from continuation
  - stored: "contact the Database Library at 573-884-7711."
  - print: "contact the Database Library at 573-884-7711.\n\nSee page 6 of this issue of Uplink to see how WMAR-Baltimore mapped the locations of sex offenders. The May-June IRE Journal also has several articles focusing on how to report on child sex offenders."

### 2004_07 [9] Newspaper winners bank on CAR

incomplete; scans 5, 19

Not recoverable: The article is marked "continued on page 22" at the end of printed page 21 (scan 19), but printed page 22 was not scanned, so the rest of the article after "gave essential details of the case." is missing.

### 2004_07 [15] PDF to text using XPDF

corrected; scans 16, 17

- **applied** (scan 17) Dropped hyphen in command
  - stored: "pdftotext layout pdfname.pdf"
  - print: "pdftotext -layout pdfname.pdf"

### 2005_01 [14] Setting up, stocking your data warehouse

incomplete; scans 14, 15

Not recoverable: The article breaks off mid-word at "data import fil-" on scan 15, which says "continued on page 23". Printed page 23 is not among the 22 scans, so the rest of the article cannot be supplied.

### 2005_03 [1] Analysis shows feds' claims about charity

incomplete; scans 1

Not recoverable: The article breaks off after "certain individuals or things," with the line "continued on page 12". Printed page 12 is not among the scans, which jump from printed page 10 (scan 10) to printed page 15 (scan 11), so the rest of the article cannot be supplied.

### 2005_09 [0] Immigrants' deadly rides

corrected; scans 1, 14, 15

- **applied** (scan 14) Pull quote inserted in body, duplicating later sentence
  - stored: "address and complaint number.\n\nOnce the spreadsheet was finished, I ran some basic calculations in Excel to find out what the leading violations were and how the violators had been punished.\n\nWhile I was putting the database together"
  - print: "address and complaint number.\n\nWhile I was putting the database together"

### 2005_11 [10] Destination: Failing schools

incomplete; scans 5

Not recoverable: The article breaks off at "At a glance it was easy to see the list" with "continued on page 13". Printed pages 11-14 were not scanned (scan 10 is printed page 10, scan 11 is printed page 15), so the rest of the article is missing.

### 2006_01 [0] Giving proper credit

corrected; scans 1, 14, 15

- **applied** (scan 14) Invented wording; continuation (scans 14-15) missing
  - stored: "contributors were often left out of the credit loop. And that sentiment is certainly credit-worthy."
  - print: "contributions often went uncredited by news organizations, and newsrooms had inconsistent policies. Credits for CAR ranged from the rare shared byline to the more common tagline to no credit at all.\n\nBased on the responses I gathered last summer to update Woods' story from print and broadcast journalists in the United States, CAR contributions seem to be getting more attention. Still, newsroom crediting policies remain diverse and sometimes imbalanced.\n\n\"I think the understanding and respect for the database analysis work has improved,\" says Brant Houston, executive director of IRE and NICAR. \"Many editors (and reporters) now understand that the work is journalism and often the foundation, context or 'tip' for a story.\"\n\n\"I think the reasons [for unfair crediting] vary and do range from inconsistency industry-wide, to just a plain lack of understanding that CAR work is journalism. In the end, the editors are the ones to educate the newsroom about the importance of CAR.\"\n\nEditors, Houston said, can do a couple of relatively easy things to educate staff: provide bylines and credit lines, and use newsroom memos to recognize the significant role CAR plays in stories.\n\nKelly Guckian, database editor for the San Antonio Express-News, says her credits have remained relatively the same since she was promoted this year from news researcher. When she makes a \"significant contribution\" to a story, she receives a credit mentioning that she \"contributed to this report.\" She anticipates bylines may be forthcoming as her involvement on projects increases.\n\nKaty Miller, a computer project specialist at the Orlando Sentinel, says she is credited as a staff writer when she makes CAR contributions. She has done CAR work for three years as a librarian and says crediting is still subjective at her newspaper and often depends on whether the reporter or editor remembers to give credit.\n\nShades of gray\n\nIn a number of newsrooms the type of credit granted depends on the level of contribution.\n\nDerek Willis of The Washington Post has been a research database editor since January 2005. Before that, he was a database specialist at The Center for Public Integrity.\n\nHe explains his work is \"more ad-hoc than specific. A good rule of thumb is that if the story can't be done without my contributions I get a byline, but in most other cases a tagline.\"\n\nRon Campbell, a reporter at The Orange County Register, describes a more detailed crediting system at his newspaper. For days- or weeks-long projects, a byline is commonplace. For \"drive-by consultations,\" in which Campbell can equip colleagues to answer their own questions, he does not expect any credit.\n\nHowever, he notes, \"The middle ground (two to four hours) is somewhat more awkward. If I spend a few hours on something, then I generally ask for a credit line. I rarely ask for a byline in this situation, though my colleagues sometimes give me one anyway.\"\n\nHis organization credits research, \"though not nearly as often as we should,\" and even credits editors, though only for major projects, Campbell adds.\n\nFor some, the expectation for credit-sharing was learned outside the newsroom. Lex Alexander, the citizen-journalism coordinator at The (Greensboro, N.C.) News & Record who has done CAR work since 1991 and worked in news for more than two decades, cited his experience in a music group.\n\n\"I was a lead singer/rhythm guitarist in a rock band, which is relevant inasmuch as our songwriting and arranging was a very collaborative effort that shaped my general outlook on credit for work thereafter.\"\n\nHis newspaper delineates between the degrees of contributions. For a \"minor illumination, the contributor gets an italicized tagline at the bottom of the story. If the data analysis is central to the story, the contributor gets a double byline.\"\n\nEven inside newspapers, crediting policies can vary.\n\nUSA Today lacks a standard policy, says Paul Overberg, database editor since 1993. \"Credit practices vary by section and even within section by team. In general, anyone who makes a material contribution is supposed to get credit, but reporters have the lowest hurdle to clear, database editors a higher hurdle, and librarians and researchers an even higher hurdle.\"\n\n\"It's rare that I get a shared byline - usually it's a 'contributing' tagline,\" he says.\n\nIn broadcast\n\nTeresa Nazario, a special projects producer at KYW- Philadelphia, notes television stations differ in their credit policies.\n\n\"Sometimes there's a place to credit,\" but most times there is not, she says.\n\nIn place of an on-air graphic with credit, which is more common for newsmagazines such as 60 Minutes or Dateline NBC, Nazario says stations will more likely give credit through specific verbal mentions, or more general ones (such as, \"the WXYZ team found\").\n\nNazario says she is sometimes filmed working with data or thumbing through records at her computer to show her contributions.\n\nHonoring contributions\n\nWhen I was promoted to a new analyst position focusing on CAR and demographics, the issue of credit-earning was paramount to me. I knew the stakes would be higher in my new position and my performance evaluated differently.\n\nOne of the first questions I posed to our metro editor, Lorie Hearn, was whether I would earn bylines on stories. I was relieved when she compared CAR to documents, public records and interview reporting. Because reporting from data and statistics was a valued type of journalism, I would be credited accordingly.\n\nIn explaining this to me, Hearn underlined one of the most central questions to the discussion at hand: What types of journalism constitute reporting?\n\nJust as Woods found in 1992, CAR specialists often suffer from somewhat of an identity crisis. There are \"journalistic\" skills and \"technological\" skills. Being the \"nerd in the corner\" creates a mystique that can diminish the authority of the expert's watchdog and writing skills.\n\nCAR supporters realize data analysis skills are similar to those of a traditional reporter. Instead of interviewing people, however, CAR experts interview data, spreadsheets and statistics.\n\nMost of the CAR experts I interviewed think the disconnect between contributions and credit was less about malice or selfishness and more about ignorance of the skills that go into CAR.\n\nLarry Gillick, an assistant professor of communication at American University in Washington, D.C, recalled running the list of deadbeat parents for WITN-Washington, N.C., when he was a night assignment editor and the station's CAR guru.\n\n\"I feed this tip to my hungry nightside reporter who jumps to the interview and gets glorious face-time uncovering the No. 1 deadbeat dad - hidden in plain sight.\" Gillick did not get credit for the CAR work, and was quick to add that he did not feel cheated out of it.\n\nOf course, there are also other questions about why journalists doing CAR care about attribution. Is it about performance evaluations? Awards? Having good methods? Transparency? Territorialism? Ego?\n\nIn truth, it is a combination of these influences.\n\nHouston says journalists care because a \"byline or credit indicates that the contribution to the story is substantial and important. By giving credit to the work done, we also send a message that this skill and methodology is a critical part of the advancement of journalism and journalists' credibility.\"\n\nAnd that sentiment is certainly credit-worthy.\n\nContact Danielle Cervantes by e-mail at danielle.cervantes@uniontrib.com."

### 2006_01 [2] Analysis finds bias in jury picks

incomplete; scans 1

Not recoverable: The article breaks off mid-sentence at "For our analysis, the dependent" on scan 1, continued on printed page 18. Printed pages 18 and 19 are not among the scans, so the rest of the article cannot be checked or supplied.

- **applied** (scan 1) Printed words missing at page end
  - stored: "meaning it has two possibilities for the value."
  - print: "meaning it has two possibilities for the value. For our analysis, the dependent"

### 2006_01 [6] Farm story gets CAR started

corrected; scans 3, 16

- **applied** (scan 3) Misplaced dashes, missing "is"
  - stored: "The section-Spring - Ag Update- one we do every year."
  - print: "The section - Spring Ag Update - is one we do every year."

- **applied** (scan 16) Missing "I"
  - stored: "in using what learned at the boot camp"
  - print: "in using what I learned at the boot camp"

- **applied** (scan 16) Missing "I"
  - stored: "tools and techniques gathered there"
  - print: "tools and techniques I gathered there"

### 2006_03 [1] Data lifts lid on DeLay money

incomplete; scans 1

Not recoverable: The article breaks off mid-sentence at "including whether lobbyist Jack Abramoff" and is marked "continued on page 12". Printed page 12 is not among the scans, so the rest of the article cannot be supplied.

### 2006_03 [7] Finding surprises in drug arrest files

corrected; scans 4, 5, 14

- **applied** (scan 4) Dropped word "I"
  - stored: "in the small towns covered"
  - print: "in the small towns I covered"

- **applied** (scan 4) Map graphic text splits sentence
  - stored: "It\n\nN. Ky's \"High\" way\n\nNUMBER OF ARRESTS\n\n471\nMarijuana\nAT EXIT 4\nCocaine\nDrug Paraphernalia\nPrescription cent sub not in container\nPossession of a controlled substance\n\n275\nU.S. 27 AT JOHN'S HILL\n\n3601 ROAD\nALEXANDRIA\n1998 PIKE AT ORCHARD\n1998\n\n3490 ROCKY VIEW\n\nFAST MAX\nU.S. 27\n\n27 AT CHAPMAN\n\nPOOLE'S CREEK AT AA HIGHWAY\n\nSPRINGSIDE\n\nU.S. 27 AT BUNNING\n27\nU.S. 27 AT DAYJO\n\n9\nWHITE CASTLE\n\nU.S. 27 Plaza AT MURNAM\nMuenan PLAZA\n\nRoad\nMEIJER\n\nIVY RIDGE\nU.S. 27 AT\n9\n\nROCKY VIEW\n\nAA HIGHWAY AT MEIJER\nGLENRIDGE\n\nAA HIGHWAY AT ENZWEILER\n\nSource: Cold Spring arrest records from Jan. 1 through April 28, 2005. Numerals indicate charges substance.\n\nis evidence of the importance"
  - print: "It is evidence of the importance"

### 2006_03 [9] Simplifying database full-text searches

corrected; scans 8, 9, 12

- **applied** (scan 8) Missing period joins sentences
  - stored: "www.nicar.org/downloads Once"
  - print: "www.nicar.org/downloads.\n\nOnce"

- **applied** (scan 9) Missing text before page jump
  - stored: "www.mysqlfront.de.)"
  - print: "Once the scripts are configured, you need to load your data tables into MySQL. (Because it's open source, you can find a variety of free tools to help with this; one is at www.mysqlfront.de.)"

### 2006_05 [7] Stats help deflate big crowd count

incomplete; scans 3

Not recoverable: The article is marked "continued on page 4" after "Excel spreadsheet and my mountain bike." Printed page 4 is not among the scans (they go from printed page 3 to page 6), so the rest of the article is missing and cannot be transcribed.

### 2006_07 [3] Bits & Bytes

corrected; scans 2, 4

- **applied** (scan 2) Missing section subheading
  - stored: "More than 800 journalists, educators"
  - print: "National Conference\n\nMore than 800 journalists, educators"

- **applied** (scan 4) Missing end of continuation
  - stored: "as soon as the agency's contractor releases updates."
  - print: "as soon as the agency's contractor releases updates.\n\nFor more information call Database Library Director Jeff Porter at 573-882-1982 or see www.ire.org/datalibrary/databases/viewdatabase.php?dbaseindex=17.\n\nEducator's Center\n\nWith a new school year almost here, now is a great time for journalism instructors to look into the IRE Educator's Center. Top educators provide syllabi for computer-assisted reporting, online research and investigative reporting curricula. A materials page includes several reporting and writing exercises as well as links to information that could be turned into exercises.\n\nThe page also includes an interactive math test, where students can practice the kind of basic math challenges journalists face - from calculating percent change to averages, medians and means. See www.ire.org/education."

### 2006_09 [1] Databases show vets get uneven treatment

incomplete; scans 1

Not recoverable: The article breaks off on scan 1 after "monthly disability check as his" with "continued on page 16". Printed page 16 (and any later continuation) is not among the scans, so the rest of the article is missing and the stored ending "colleague from another state." cannot be confirmed in print.

- **applied** (scan 1) Ending not on scanned page; invented
  - stored: "disability check as his colleague from another state."
  - print: "disability check as his"

### 2006_11 [7] These sources speak when subjects won't

incomplete; scans 3

Not recoverable: The article is marked "continued on page 14" after "visit your state bar association Web" on scan 3. Printed page 14 is not among the scans (they go from printed page 13 to 18), so the rest of the article is missing, and the stored final word "site." cannot be checked.

- **applied** (scan 3) Not article text; garbled from screenshot
  - stored: "The \"Who is John Doe\" page summarizes key resources as follows: John Doe was born, or married, or died — www.vitalchek.com (~$15); had previous addresses, relatives, associates — www.accurint.com (~$5); was involved in a lawsuit, bankruptcy, divorce, probate, criminal or traffic violations — local and county courts on site; federal court index via PACER at http://pacer.psc.uscourts.gov/; has a home phone — reverse directory: who else is there?; or owns real estate — county assessor, recorder; runs web site; drives — state agency; flies — FAA; votes — county agency; OTRE & can state or county licensing; Done."
  - print: ""

### 2007_01 [0] DATA REVEALS CITY WORKERS' BONUS PAY

corrected; scans 1, 9, 10

- **applied** (scan 1) Dropped dashes
  - stored: "extra money totaling about $4 million since Mayor White"
  - print: "extra money - totaling about $4 million - since Mayor White"

- **applied** (scan 9) Paragraph out of order; moved here
  - stored: "By that time, I had plenty of paper documents."
  - print: "I already obtained an updated database with city employees' base salaries, but it didn't reflect bonuses. Thanks to new records, I learned that City Council members regularly doled out bonuses to their staffers. So, I wondered, how many of the 21,000 other city employees got bonuses?\n\nBy that time, I had plenty of paper documents."

- **applied** (scan 9) Removed from wrong position
  - stored: "I already obtained an updated database with city employees' base salaries, but it didn't reflect bonuses. Thanks to new records, I learned that City Council members regularly doled out bonuses to their staffers. So, I wondered, how many of the 21,000 other city employees got bonuses?\n\nRemembering Boot Camp,"
  - print: "Remembering Boot Camp,"

- **applied** (scan 9) Missing printed reference
  - stored: "essentially a big W2 form."
  - print: "essentially a big W2 form. [see above]"

- **applied** (scan 10) Missing printed reference
  - stored: "The raw data was in decent shape."
  - print: "The raw data [see top] was in decent shape."

- **applied** (scan 10) Missing printed reference
  - stored: "looking at specific employees."
  - print: "looking at specific employees [see right]."

- **applied** (scan 10) Missing word, sentence wrongly split
  - stored: "checked my SQL language. I trusted the trends"
  - print: "checked my SQL language - until I trusted the trends"

- **applied** (scan 10) Missing word and dash
  - stored: "own timetable and which might"
  - print: "own timetable and terms - which might"

### 2007_01 [8] DRILL FOR OIL DATA ON OPEC SITE

corrected; scans 5

- **applied** (scan 5) Missing word and inner quotes
  - stored: "\"He said, can.\""
  - print: "\"He said, 'Oil can.'\""

- **applied** (scan 5) Pull quote repeated in body text
  - stored: "The influential organization of countries that produce oil, the Organization of the Petroleum Exporting Countries, or OPEC, has its own Web site and numerous tables, which are easily downloadable and already in Excel format, that can provide numbers and perspective to stories about oil imports and exports, the transportation of petroleum products and, of course, pricing.\n\nThe Web site, www.opec.org,"
  - print: "The Web site, www.opec.org,"

### 2007_01 [14] TUNING UP YOUR ACCESS TABLES

corrected; scans 15, 16, 17

- **applied** (scan 15) Garbled table name, missing figure reference
  - stored: "building types, which contains building type information."
  - print: "building_types, which contains building type information. (See figure 1.)"

- **applied** (scan 15) Missing field name
  - stored: "We'll join these using the which is common"
  - print: "We'll join these using the type_code field, which is common"

- **applied** (scan 15) Garbled table name
  - stored: "the building types table first"
  - print: "the building_types table first"

- **applied** (scan 15) Missing field name
  - stored: "Click on the field to select it"
  - print: "Click on the type_code field to select it"

- **applied** (scan 16) Missing figure reference
  - stored: "one for each building type."
  - print: "one for each building type. (See figure 2.)"

- **applied** (scan 16) Missing dot in file extension
  - stored: "guts of your mdb file"
  - print: "guts of your .mdb file"

- **applied** (scan 16) Missing figure reference
  - stored: "repeats of the codes."
  - print: "repeats of the codes. (See figure 3.)"

- **applied** (scan 17) Missing figure reference
  - stored: "Key button on the toolbar."
  - print: "Key button on the toolbar. (See figure 4.)"

- **applied** (scan 17) Missing figure reference
  - stored: "sequentially numbers the records.)"
  - print: "sequentially numbers the records. See figure 5.)"

- **applied** (scan 17) Missing figure reference
  - stored: "You've created the Primary Key field!"
  - print: "You've created the Primary Key field! (See figure 6.)"

### 2007_03 [7] IRE spring training

corrected; scans 3

Not recoverable: The left edge of the column on scan 3 is cut off, losing the first letter or two of the lines in the headline and first two paragraphs; the stored wording fits what is visible and was kept.

- **applied** (scan 3) Items out of order; restore printed order
  - stored: "will feature CAR sessions:"
  - print: "will feature CAR sessions.\n\nThe Watchdog Journalism series, (www.ire.org/training/watchdogjournalism.html) designed for reporters and editors at small or mid-sized papers or bureaus of larger papers, will feature CAR training at several events. You must register for the Watchdog Workshop to attend the CAR sessions; space is limited.\n\nBetter Watchdog Workshop, April 14-15, in Syracuse, N.Y. (www.ire.org/training/betterwatchdog/Syracuse07.html) Beginning Excel.\n\nBetter Watchdog Workshop, April 28-29, in Oklahoma City. (www.ire.org/training/betterwatchdog/Oklahoma07.html) Beginning Excel."

- **applied** (scan 3) Dropped word "in"
  - stored: "a Money Politics workshop"
  - print: "a Money in Politics workshop"

- **applied** (scan 3) Items moved to printed position above
  - stored: "use CAR in your news organization.\n\nBetter Watchdog Workshop, April 28-29, in Oklahoma City. (www.ire.org/training/betterwatchdog/Oklahoma07.html) Beginning Excel.\n\nBetter Watchdog Workshop, April 14-15, in Syracuse, N.Y. (www.ire.org/training/betterwatchdog/Syracuse07.html) Beginning Excel.\n\nThe Watchdog Journalism series, (www.ire.org/training/watchdogjournalism.html) designed for reporters and editors at small or mid-sized papers or bureaus of larger papers, will feature CAR training at several events. You must register for the Watchdog Workshop to attend the CAR sessions; space is limited."
  - print: "use CAR in your news organization."
