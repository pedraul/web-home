"""The starting course catalogue: digital skills and programming.

Loaded once by migration 0002. Staff edit or add courses in the admin afterwards.
Quiz answers are given as the 0-based position of the correct option.
"""


def V(title, minutes, points=()):
    return {"kind": "video", "title": title, "minutes": minutes, "key_points": "\n".join(points)}


def R(title, minutes, body, points=()):
    return {"kind": "reading", "title": title, "minutes": minutes, "body": body, "key_points": "\n".join(points)}


def Q(title, due_days, questions):
    return {"kind": "quiz", "title": title, "minutes": 10, "due_days": due_days, "questions": questions}


def A(title, due_days, brief):
    return {"kind": "assignment", "title": title, "minutes": 60, "due_days": due_days, "brief": brief}


INSTRUCTORS = {
    "grace": ("Grace Ingabire", "IT support specialist"),
    "eric": ("Eric Mugisha", "Data analyst"),
    "patrick": ("Patrick Habimana", "Web developer"),
    "jean": ("Jean Claude Niyonzima", "Software engineer"),
    "aline": ("Aline Uwimana", "Graphic and digital designer"),
}

COURSES = [
    {
        "title": "Computer & Internet Basics",
        "instructor": "grace", "category": "Digital Skills", "level": "Beginner", "hours": 6, "price": 0,
        "icon": "globe", "colors": ("#0b6470", "#22b8c6"),
        "description": "Use a computer with confidence: files and folders, browsing, email and staying safe online. "
                       "Perfect if you are starting from zero.",
        "sections": [
            ("Getting started with computers", [
                V("Welcome to the course", 4, [
                    "How the course works and how to earn your certificate",
                    "What you need: a computer or smartphone and an internet connection",
                    "How to ask your instructor a question in the Q&A tab",
                ]),
                V("Parts of a computer", 9, [
                    "The difference between hardware and software",
                    "Input, output and storage devices",
                    "Laptops, desktops, tablets and smartphones compared",
                ]),
                V("Using the keyboard and mouse", 8, [
                    "Typing, deleting and selecting text",
                    "Left click, right click, double click and scrolling",
                    "Keyboard shortcuts that save time: copy, paste and undo",
                ]),
                R("Files and folders", 6,
                  "Everything you save on a computer is a file: a letter, a photo, a spreadsheet. Folders hold files "
                  "so you can find them again, just like folders in an office cabinet.\n\n"
                  "Good habits:\n\n"
                  "- Give files clear names, for example Invoice-2026-03-Kigali-Shop.pdf, not Document1.\n"
                  "- Create one folder per project or per month, and keep your Desktop tidy.\n"
                  "- The part after the dot (.pdf, .docx, .jpg) is the file type. It tells the computer which app opens it.\n"
                  "- Deleted files go to the Recycle Bin first, so you can still restore them.\n\n"
                  "Practice: create a folder called My Course, then save a short text file inside it."),
                Q("Quiz: Computer basics", 7, [
                    ("Which of these is software?",
                     ["The keyboard", "The monitor", "A web browser such as Chrome", "The hard drive"], 2,
                     "Software is a program that runs on the computer. The others are physical hardware."),
                    ("Which device is used for input?",
                     ["Printer", "Speaker", "Monitor", "Keyboard"], 3,
                     "You give the computer information with input devices such as the keyboard and mouse."),
                    ("What is the keyboard shortcut to copy on Windows?",
                     ["Ctrl + C", "Ctrl + V", "Ctrl + Z", "Ctrl + P"], 0,
                     "Ctrl + C copies, Ctrl + V pastes, Ctrl + Z undoes and Ctrl + P prints."),
                    ("Which file name is the clearest?",
                     ["Document1.docx", "New file (3).docx", "Rent-receipt-2026-01.pdf", "aaa.pdf"], 2,
                     "A good file name says what the file is and when it is from."),
                ]),
            ]),
            ("The internet and email", [
                V("How the internet works", 8, [
                    "What a website, a browser and a web address are",
                    "Mobile data and Wi-Fi",
                    "Why https:// and the padlock matter",
                ]),
                V("Searching the web like a pro", 10, [
                    "Choosing good search words",
                    "Using quotation marks to search for an exact phrase",
                    "Judging whether a website can be trusted",
                ]),
                V("Creating and using an email account", 12),
                V("Writing a professional email", 9, [
                    "A clear subject line",
                    "Greeting, short message and polite closing",
                    "Attaching files and checking before you send",
                ]),
                Q("Quiz: Internet and email", 14, [
                    ("What does the padlock next to a web address tell you?",
                     ["The site is free", "The connection to the site is encrypted",
                      "The site is run by the government", "The site has no adverts"], 1,
                     "The padlock (https) means data between you and the site is encrypted. "
                     "It does not prove the site itself is honest."),
                    ("Which search finds pages with the exact phrase “mobile money fees”?",
                     ["mobile money fees", "“mobile money fees”", "mobile + money + fees", "fees?"], 1,
                     "Quotation marks tell the search engine to look for the exact phrase."),
                    ("Which email subject line is best?",
                     ["Hello", "Urgent!!!", "Quotation request: 20 school uniforms", "(no subject)"], 2,
                     "A good subject tells the reader what the email is about before they open it."),
                    ("What does CC mean in an email?",
                     ["Close conversation", "Send a copy to someone else", "Cancel and clear", "Confidential content"], 1,
                     "CC (carbon copy) sends a copy to people who should be informed."),
                ]),
            ]),
            ("Working online safely", [
                V("Strong passwords and two-step verification", 8, [
                    "What makes a password strong",
                    "Why you should never reuse passwords",
                    "Turning on two-step verification",
                ]),
                V("Spotting scams and fake messages", 9),
                R("Saving files in the cloud", 7,
                  "Cloud storage such as Google Drive or OneDrive keeps your files on the internet as well as on "
                  "your device. If your laptop is lost or broken, your files are still safe.\n\n"
                  "- Sign in to Google Drive with your Gmail account to get 15 GB free.\n"
                  "- Upload files by dragging them into the browser window.\n"
                  "- Share a file by clicking Share and entering the other person’s email address. "
                  "Choose Viewer if they should only read it.\n"
                  "- Turn on automatic backup for your phone’s photos.\n\n"
                  "Be careful with “Anyone with the link” sharing: anyone who gets the link can open the file."),
                Q("Final quiz", 21, [
                    ("Which password is the strongest?",
                     ["123456", "kigali2026", "Blue-Mango-Rain-47!", "password"], 2,
                     "Long passwords that mix several words, numbers and symbols are much harder to guess."),
                    ("You receive an SMS saying you won a prize and must send a fee first. What should you do?",
                     ["Pay quickly before the offer ends", "Ignore it or report it as a scam",
                      "Reply with your PIN", "Forward it to friends"], 1,
                     "Asking for money to release a prize is a classic scam. Never send money or your PIN."),
                    ("What does two-step verification add?",
                     ["A second password you must remember", "A code from your phone in addition to your password",
                      "A faster internet connection", "A free email address"], 1,
                     "Even if someone learns your password, they also need the code sent to your phone."),
                    ("Why save files in cloud storage?",
                     ["They open faster", "They are still safe if your device is lost or broken",
                      "They no longer need a name", "It removes viruses"], 1,
                     "Cloud storage keeps a copy of your files away from your device."),
                    ("Who should you share your mobile money PIN with?",
                     ["The bank agent", "A customer care caller", "Your best friend", "Nobody"], 3,
                     "Real staff never ask for your PIN. Keep it to yourself."),
                ]),
                A("Assignment: Send a professional email", 28,
                  "Write a professional email asking a local business for a price quotation. Include a clear subject "
                  "line, a greeting, what you need (quantity and date), a polite closing and your signature. "
                  "Upload a screenshot of the email or paste the text in the comment box."),
            ]),
        ],
    },
    {
        "title": "Word, Excel & PowerPoint Essentials",
        "instructor": "eric", "category": "Digital Skills", "level": "Beginner", "hours": 10, "price": 10000,
        "icon": "file", "colors": ("#0d2f9e", "#4f80ff"),
        "description": "Create clean documents, simple spreadsheets and clear presentations — the everyday office "
                       "skills every employer expects.",
        "sections": [
            ("Microsoft Word", [
                V("Creating and saving documents", 10, [
                    "Starting from a blank document or a template",
                    "Saving, renaming and saving as PDF",
                    "Finding your documents again",
                ]),
                V("Formatting text and paragraphs", 12, [
                    "Fonts, sizes, bold and italics",
                    "Headings and styles for long documents",
                    "Alignment, spacing and bullet lists",
                ]),
                V("Tables, pictures and page layout", 11),
                Q("Quiz: Word", 7, [
                    ("Why use Heading styles instead of just making text bigger?",
                     ["They look more colourful", "Word can build a table of contents and navigation from them",
                      "They use less paper", "They stop spelling mistakes"], 1,
                     "Headings give your document a structure Word understands."),
                    ("How do you send a document that looks the same on every computer?",
                     ["Save it as PDF", "Print it", "Copy it into an email", "Make the font bigger"], 0,
                     "A PDF keeps fonts and layout exactly as you designed them."),
                    ("Which shortcut makes selected text bold?",
                     ["Ctrl + B", "Ctrl + I", "Ctrl + U", "Ctrl + S"], 0,
                     "Ctrl + B is bold, Ctrl + I italic, Ctrl + U underline and Ctrl + S save."),
                    ("What is the best way to show prices for several products in Word?",
                     ["Spaces between words", "A table", "A picture of the prices", "One long sentence"], 1,
                     "Tables keep rows and columns neatly aligned."),
                ]),
            ]),
            ("Microsoft Excel", [
                V("Cells, rows and columns", 10, [
                    "How cells are named: A1, B2, C3",
                    "Entering numbers, text and dates",
                    "Resizing columns and freezing the top row",
                ]),
                V("Formulas and functions: SUM, AVERAGE, IF", 14, [
                    "Every formula starts with =",
                    "Adding a column with SUM and finding the average",
                    "Making decisions with IF",
                ]),
                V("Sorting, filtering and charts", 12),
                Q("Quiz: Excel", 14, [
                    ("Which formula adds the numbers in cells A1 to A10?",
                     ["=ADD(A1:A10)", "=SUM(A1:A10)", "=TOTAL(A1-A10)", "SUM A1 to A10"], 1,
                     "SUM adds a range. The colon means “from A1 to A10”."),
                    ("What does every Excel formula start with?",
                     ["#", "=", "+", "@"], 1,
                     "An equals sign tells Excel that what follows is a formula."),
                    ("=IF(B2>=50,\"Pass\",\"Fail\") shows what when B2 is 72?",
                     ["Fail", "72", "Pass", "An error"], 2,
                     "72 is greater than or equal to 50, so the IF returns “Pass”."),
                    ("Which tool shows only the rows you want, such as sales from Kigali?",
                     ["Filter", "Merge cells", "Spell check", "Page layout"], 0,
                     "A filter hides rows that don’t match what you pick."),
                ]),
            ]),
            ("Microsoft PowerPoint", [
                V("Designing clear slides", 10, [
                    "One idea per slide",
                    "Big text, few words",
                    "Using a consistent theme",
                ]),
                V("Pictures, charts and transitions", 9),
                R("Presenting with confidence", 6,
                  "A good presentation is a conversation, not a reading exercise.\n\n"
                  "- Practise out loud at least twice, and time yourself.\n"
                  "- Keep slides short: your voice carries the details.\n"
                  "- Look at your audience, not at the screen.\n"
                  "- Start with why the topic matters to them, and end with one clear next step.\n"
                  "- Use Presenter View to see your notes while the audience sees only the slide."),
                Q("Final quiz", 21, [
                    ("Which slide is easiest for an audience to read?",
                     ["A full paragraph in small text", "A title and three short points",
                      "Ten bullet points", "White text on a pale yellow background"], 1,
                     "Short points and big text let people listen to you instead of reading."),
                    ("Which Excel function calculates the average of a list of numbers?",
                     ["=MAX()", "=AVERAGE()", "=COUNT()", "=MIN()"], 1,
                     "AVERAGE returns the arithmetic mean of the numbers."),
                    ("You need the same header and logo on every page of a report. Where do you put it in Word?",
                     ["In the header", "At the top of each page by hand", "In a text box on page 1", "In the footer only"], 0,
                     "The header repeats automatically on every page."),
                    ("What does Presenter View show you?",
                     ["Only the audience’s view", "Your notes, the next slide and a timer",
                      "Spelling errors", "The file size"], 1,
                     "Presenter View helps you present without reading from the slides."),
                    ("Which file type is a PowerPoint presentation?",
                     [".xlsx", ".docx", ".pptx", ".pdf"], 2,
                     ".pptx is PowerPoint, .docx is Word and .xlsx is Excel."),
                ]),
                A("Final project: A report and a presentation", 30,
                  "Choose a small business you know. In Word, write a one-page report with a heading, a short "
                  "description and a table of five products and prices. In Excel, total the prices and add a chart. "
                  "In PowerPoint, make a 4-slide presentation of the business. Upload the three files in one ZIP, "
                  "or upload a PDF that contains all three."),
            ]),
        ],
    },
    {
        "title": "Cybersecurity Essentials",
        "instructor": "grace", "category": "Cybersecurity", "level": "Beginner", "hours": 5, "price": 0,
        "icon": "shield", "colors": ("#0d2470", "#3c76ff"),
        "description": "Protect yourself and your business online: passwords, phishing, safe mobile money, "
                       "backups and what to do if something goes wrong.",
        "sections": [
            ("Understanding the threats", [
                V("Why cybersecurity matters", 6),
                V("Phishing, malware and scams", 11, [
                    "How phishing emails and SMS try to trick you",
                    "What malware is and how it spreads",
                    "Warning signs of a scam",
                ]),
                V("Social engineering: when criminals target people", 9),
                Q("Quiz: Online threats", 7, [
                    ("What is phishing?",
                     ["A way to speed up the internet", "A fake message that tries to steal your details",
                      "A type of antivirus", "A backup method"], 1,
                     "Phishing messages pretend to be someone you trust so you hand over passwords or money."),
                    ("Which is a common warning sign of a scam message?",
                     ["It uses your correct name", "It creates urgency: “act now or lose your account”",
                      "It comes from a saved contact you called yesterday", "It has no links"], 1,
                     "Pressure to act immediately is a classic trick so you don’t stop and think."),
                    ("What is malware?",
                     ["Software designed to harm your device or steal data", "A slow internet connection",
                      "A broken keyboard", "An expired password"], 0,
                     "Malware includes viruses, spyware and ransomware."),
                    ("Someone calls claiming to be from your bank and asks for a code you just received. You should…",
                     ["Read the code to them", "Hang up and call the bank on its official number",
                      "Send it by SMS instead", "Give half the code"], 1,
                     "Banks never ask for one-time codes. Verify by calling the official number yourself."),
                ]),
            ]),
            ("Protecting yourself", [
                V("Passwords, password managers and 2-step verification", 10),
                V("Keeping devices and apps updated", 7),
                V("Safe mobile money and online payments", 9, [
                    "Keeping your PIN secret",
                    "Checking the name before you confirm a payment",
                    "What to do if you sent money to the wrong number",
                ]),
                R("Using public Wi-Fi safely", 5,
                  "Free Wi-Fi in cafés, hotels and buses is convenient but not private.\n\n"
                  "- Avoid logging in to your bank or mobile money on public Wi-Fi. Use mobile data instead.\n"
                  "- Check the exact network name with staff: criminals create look-alike networks.\n"
                  "- Only use websites with https:// in the address.\n"
                  "- Turn off automatic connection to open networks on your phone.\n"
                  "- Log out when you finish, especially on shared computers."),
                Q("Quiz: Staying protected", 14, [
                    ("Why do software updates matter for security?",
                     ["They change the colours", "They fix security holes that attackers use",
                      "They delete old files", "They make passwords shorter"], 1,
                     "Many attacks use known weaknesses that updates have already fixed."),
                    ("What does a password manager do?",
                     ["Shares your passwords with friends", "Creates and remembers strong, unique passwords",
                      "Removes the need for any password", "Speeds up your phone"], 1,
                     "A password manager lets you use a different strong password everywhere."),
                    ("Before confirming a mobile money payment you should check…",
                     ["The weather", "The recipient’s name shown on the screen", "Your battery level", "Nothing"], 1,
                     "The name confirms you are paying the right person."),
                    ("Which is safest for checking your bank balance in a café?",
                     ["The café’s open Wi-Fi", "Your own mobile data", "A stranger’s hotspot", "Any network with good signal"], 1,
                     "Your mobile data connection is not shared with strangers."),
                ]),
            ]),
            ("Protecting your business", [
                V("Backups that save the day", 8, [
                    "The 3-2-1 backup rule",
                    "Automatic backups to the cloud",
                    "Testing that you can restore files",
                ]),
                V("Handling customer data responsibly", 8),
                V("What to do if you are hacked", 9),
                Q("Final quiz", 21, [
                    ("What does the 3-2-1 backup rule recommend?",
                     ["3 passwords, 2 phones, 1 laptop",
                      "3 copies of your data, on 2 kinds of storage, with 1 copy kept elsewhere",
                      "Back up 3 times a year", "Use 2-step verification on 1 account"], 1,
                     "Several copies in different places protect you from theft, fire and ransomware."),
                    ("Ransomware locked your files. What protects you best?",
                     ["Paying immediately", "A recent backup you can restore", "Restarting many times",
                      "Buying a new mouse"], 1,
                     "With a backup you can restore your files without paying criminals."),
                    ("A customer’s phone number and ID number are…",
                     ["Free to share", "Personal data you must protect", "Public information", "Only useful for marketing"], 1,
                     "Collect only what you need, and keep it safe."),
                    ("Your email account was hacked. What should you do first?",
                     ["Wait and see", "Change the password and turn on 2-step verification",
                      "Delete all your emails", "Create a new account and ignore the old one"], 1,
                     "Lock the attacker out first, then warn your contacts and check your settings."),
                    ("Which is the strongest protection for an important account?",
                     ["A short password", "The same password as your other accounts",
                      "A long unique password plus 2-step verification", "Writing the password on your desk"], 2,
                     "Unique passwords and a second step stop most account takeovers."),
                ]),
            ]),
        ],
    },
    {
        "title": "Introduction to Web Development",
        "instructor": "patrick", "category": "Web Development", "level": "Beginner", "hours": 14, "price": 20000,
        "icon": "code", "colors": ("#4224a8", "#8b6cff"),
        "description": "Build and publish your first website with HTML, CSS and a little JavaScript.",
        "sections": [
            ("HTML", [
                V("How the web works", 8, [
                    "Browsers, servers and web addresses",
                    "What happens when you open a website",
                    "The three languages of the web: HTML, CSS and JavaScript",
                ]),
                V("Your first web page", 12, [
                    "Installing a code editor (VS Code)",
                    "The basic structure of an HTML page",
                    "Opening your page in the browser",
                ]),
                V("Text, links & images", 11),
                V("Forms", 10),
                Q("Quiz: HTML", 7, [
                    ("What does HTML describe?",
                     ["The structure and content of a page", "The colours of a page",
                      "The database", "The internet connection"], 0,
                     "HTML gives a page its structure: headings, paragraphs, links, images and forms."),
                    ("Which tag creates a link?",
                     ["<link>", "<a>", "<href>", "<url>"], 1,
                     "The <a> (anchor) tag makes a link; its href attribute holds the address."),
                    ("Which attribute describes an image for people who can’t see it?",
                     ["title", "src", "alt", "name"], 2,
                     "alt text is read by screen readers and shown if the image fails to load."),
                    ("Which tag is the main heading of a page?",
                     ["<h1>", "<head>", "<header>", "<p>"], 0,
                     "<h1> is the top-level heading. <head> holds information about the page instead."),
                ]),
            ]),
            ("CSS", [
                V("Styling basics", 12, [
                    "Selectors, properties and values",
                    "Linking a stylesheet to your page",
                    "The box model: margin, border and padding",
                ]),
                V("Layout with Flexbox", 14),
                V("Responsive design", 13, [
                    "Why most visitors use phones",
                    "The viewport meta tag",
                    "Media queries for different screen sizes",
                ]),
                V("Colours & fonts", 8),
                Q("Quiz: CSS", 14, [
                    ("Which CSS rule makes all paragraphs blue?",
                     ["p { color: blue; }", "<p color=blue>", "p = blue", "paragraph { text: blue }"], 0,
                     "Selector p, property color, value blue."),
                    ("In the box model, what is the space between the content and the border?",
                     ["Margin", "Padding", "Outline", "Gap"], 1,
                     "Padding is inside the border; margin is outside it."),
                    ("What does display: flex do on a container?",
                     ["Hides it", "Lays its children out in a row or column", "Makes text bold", "Adds a border"], 1,
                     "Flexbox arranges the container’s children and makes alignment easy."),
                    ("What are media queries used for?",
                     ["Playing videos", "Applying styles for certain screen sizes", "Loading fonts", "Sending forms"], 1,
                     "Media queries make a site responsive, for example a single column on phones."),
                ]),
            ]),
            ("JavaScript & publishing", [
                V("JavaScript basics", 15),
                V("Events & interactivity", 13),
                V("Publishing your site", 9, [
                    "Choosing a host: GitHub Pages, Netlify or PythonAnywhere",
                    "Uploading your files",
                    "Connecting your own domain name",
                ]),
                Q("Final quiz", 21, [
                    ("Which language adds behaviour, such as reacting to clicks?",
                     ["HTML", "CSS", "JavaScript", "SQL"], 2,
                     "JavaScript makes pages interactive."),
                    ("Where should the <meta name=\"viewport\"> tag go?",
                     ["In <head>", "At the end of <body>", "In the CSS file", "Inside an <a> tag"], 0,
                     "Meta tags describe the page and belong in the <head>."),
                    ("Which CSS property changes the space outside an element’s border?",
                     ["padding", "margin", "border-width", "font-size"], 1,
                     "Margin is the space outside the border."),
                    ("What does addEventListener('click', fn) do?",
                     ["Runs fn when the element is clicked", "Deletes the element", "Opens a new tab", "Styles the element"], 0,
                     "It connects a function to an event."),
                    ("To show your site to the world you need to…",
                     ["Email the HTML file", "Publish it on a web host", "Print it", "Save it on a USB stick"], 1,
                     "A web host serves your files at a public address."),
                ]),
                A("Final project: Personal website", 30,
                  "Build a personal website with at least three pages: Home, About and Contact. Use semantic HTML, "
                  "an external CSS file, a layout that works on phones, and one interactive feature in JavaScript "
                  "(for example a menu button or a form check). Publish it and paste the link in the comment box, "
                  "or upload your files as a ZIP."),
            ]),
        ],
    },
    {
        "title": "Python Programming for Beginners",
        "instructor": "jean", "category": "Programming", "level": "Beginner", "hours": 16, "price": 20000,
        "icon": "terminal", "colors": ("#0b6b3c", "#34c07c"),
        "description": "Learn to code with Python, one of the most popular programming languages. Write real "
                       "programs, from a simple calculator to a working expense tracker.",
        "sections": [
            ("Getting started", [
                V("Welcome and installing Python", 8, [
                    "What programming is and what Python is used for",
                    "Installing Python and VS Code",
                    "Running your first line of code",
                ]),
                V("Your first program: print() and input()", 10, [
                    "Showing text with print()",
                    "Asking the user a question with input()",
                    "Comments with #",
                ]),
                V("Variables and data types", 12, [
                    "Storing values in variables",
                    "Strings, integers, floats and booleans",
                    "Converting between types with int() and str()",
                ]),
                V("Numbers, text and simple maths", 11),
                Q("Quiz: Python basics", 7, [
                    ("What does print(\"Hello\") do?",
                     ["Prints on paper", "Shows Hello on the screen", "Saves a file called Hello", "Nothing"], 1,
                     "print() displays a value in the console."),
                    ("What is the type of the value 3.5?",
                     ["int", "str", "float", "bool"], 2,
                     "Numbers with a decimal point are floats."),
                    ("input() always returns which type?",
                     ["int", "str", "float", "list"], 1,
                     "input() returns text. Use int() or float() to turn it into a number."),
                    ("What is the result of 7 // 2 in Python?",
                     ["3.5", "3", "4", "1"], 1,
                     "// is floor division: it drops the decimal part."),
                ]),
            ]),
            ("Decisions, loops and collections", [
                V("Making decisions with if, elif and else", 12),
                V("Repeating with for and while loops", 14, [
                    "Looping over a range of numbers",
                    "Looping over the items in a list",
                    "Stopping a while loop safely",
                ]),
                V("Lists", 12),
                V("Dictionaries", 11, [
                    "Storing pairs of keys and values",
                    "Reading, adding and updating entries",
                    "Looping over a dictionary",
                ]),
                Q("Quiz: Control flow and collections", 14, [
                    ("How many times does for i in range(5): run?",
                     ["4", "5", "6", "Forever"], 1,
                     "range(5) gives 0, 1, 2, 3 and 4: five values."),
                    ("prices = [500, 1200, 800]. What is prices[1]?",
                     ["500", "1200", "800", "An error"], 1,
                     "List positions start at 0, so prices[1] is the second item."),
                    ("Which collection stores key–value pairs such as {\"milk\": 600}?",
                     ["list", "tuple", "dictionary", "string"], 2,
                     "Dictionaries map keys to values."),
                    ("What does elif mean?",
                     ["End of loop", "Else if: another condition to check", "A type of list", "An error"], 1,
                     "elif checks another condition when the earlier ones were false."),
                ]),
            ]),
            ("Functions, files and projects", [
                V("Writing your own functions", 13, [
                    "Defining a function with def",
                    "Parameters and return values",
                    "Breaking a big problem into small functions",
                ]),
                V("Reading and writing files", 11),
                R("Handling errors with try and except", 7,
                  "Programs meet unexpected input: a user types “ten” instead of 10, or a file is missing. "
                  "Without handling, Python stops with an error.\n\n"
                  "Wrap risky code in try, and say what to do in except:\n\n"
                  "- try: amount = int(input(\"Amount: \"))\n"
                  "- except ValueError: print(\"Please type a number.\")\n\n"
                  "Catch specific errors (ValueError, FileNotFoundError) rather than everything, so real bugs "
                  "still show up. Use a while loop to keep asking until the input is valid."),
                Q("Final quiz", 21, [
                    ("Which keyword defines a function?",
                     ["function", "def", "fun", "define"], 1,
                     "def starts a function definition in Python."),
                    ("What does return do in a function?",
                     ["Prints a value", "Sends a value back to the code that called the function",
                      "Stops Python completely", "Repeats the function"], 1,
                     "return hands a result back to the caller."),
                    ("Which error happens with int(\"ten\")?",
                     ["ValueError", "NameError", "ZeroDivisionError", "No error"], 0,
                     "The text “ten” can’t be turned into an integer, so Python raises ValueError."),
                    ("Which mode opens a file to add lines at the end without deleting it?",
                     ["\"r\"", "\"w\"", "\"a\"", "\"x\""], 2,
                     "\"a\" means append. \"w\" would erase the file first."),
                    ("What is printed? total = 0, then for p in [200, 300]: total += p, then print(total)",
                     ["0", "300", "500", "200300"], 2,
                     "The loop adds 200 and then 300 to total."),
                ]),
                A("Final project: Expense tracker", 30,
                  "Write a Python program that lets a user add expenses (description and amount), list all "
                  "expenses, and show the total. Save the expenses to a file so they are still there next time. "
                  "Handle wrong input with try/except. Upload your .py file (or a ZIP) and describe how to run it."),
            ]),
        ],
    },
    {
        "title": "JavaScript Programming Fundamentals",
        "instructor": "patrick", "category": "Programming", "level": "Beginner", "hours": 12, "price": 18000,
        "icon": "braces", "colors": ("#b34a08", "#ff9b52"),
        "description": "Make web pages interactive. Learn variables, functions, the DOM, events and how to fetch "
                       "data from an API.",
        "sections": [
            ("JavaScript basics", [
                V("Where JavaScript runs", 7),
                V("Variables, types and operators", 12, [
                    "let and const",
                    "Numbers, strings and booleans",
                    "Comparing with === instead of ==",
                ]),
                V("Functions", 13),
                V("Arrays and objects", 13),
                Q("Quiz: JavaScript basics", 7, [
                    ("Which keyword declares a value that should not be reassigned?",
                     ["var", "let", "const", "static"], 2,
                     "const prevents reassignment; use let for values that change."),
                    ("What is the result of \"5\" + 2 in JavaScript?",
                     ["7", "\"52\"", "An error", "3"], 1,
                     "When one side is a string, + joins text."),
                    ("Which comparison checks value and type?",
                     ["=", "==", "===", "=>"], 2,
                     "=== is strict equality and avoids surprising type conversions."),
                    ("How do you read the name in const user = { name: \"Aline\" }?",
                     ["user[name]", "user.name", "user->name", "name.user"], 1,
                     "Dot notation reads a property of an object."),
                ]),
            ]),
            ("Working with web pages", [
                V("Selecting elements with the DOM", 11, [
                    "What the DOM is",
                    "document.querySelector",
                    "Reading and changing text",
                ]),
                V("Events and user input", 12),
                V("Changing the page", 10),
                Q("Quiz: The DOM and events", 14, [
                    ("What does document.querySelector(\"#total\") return?",
                     ["All elements", "The element with id total", "The page title", "A CSS file"], 1,
                     "# selects by id, like in CSS."),
                    ("Which event fires when a form is sent?",
                     ["click", "submit", "load", "change"], 1,
                     "Listen for submit on the form element."),
                    ("What does event.preventDefault() do in a submit handler?",
                     ["Deletes the form", "Stops the browser’s default page reload",
                      "Sends the form twice", "Clears all inputs"], 1,
                     "It lets your JavaScript handle the form instead."),
                    ("How do you safely set plain text inside an element?",
                     ["element.textContent = text", "element.innerHTML = text with user input",
                      "document.write(text)", "element.style = text"], 0,
                     "textContent never runs HTML, which protects against injected code."),
                ]),
            ]),
            ("Real-world JavaScript", [
                V("Fetching data from an API", 14, [
                    "What an API is",
                    "fetch(), promises and await",
                    "Showing loading and error messages",
                ]),
                V("Saving data in localStorage", 9),
                R("Debugging with browser DevTools", 6,
                  "Every browser has developer tools: press F12 (or right-click and choose Inspect).\n\n"
                  "- The Console shows errors in red and the output of console.log().\n"
                  "- The Elements tab shows the live HTML and CSS: you can edit them to experiment.\n"
                  "- The Network tab shows each request, which helps when fetch() fails.\n"
                  "- In Sources, click a line number to set a breakpoint and pause your code there.\n\n"
                  "Read error messages carefully: they tell you the file and line number."),
                Q("Final quiz", 21, [
                    ("What does fetch() return?",
                     ["The data directly", "A promise", "An HTML element", "A string of CSS"], 1,
                     "fetch() returns a promise; use await or .then() to get the response."),
                    ("Where do you see console.log() output?",
                     ["In the page title", "In the browser DevTools console", "In the address bar", "In localStorage"], 1,
                     "Open DevTools with F12 and look at the Console."),
                    ("localStorage stores values as…",
                     ["Numbers", "Strings", "Functions", "Images only"], 1,
                     "Use JSON.stringify() to save objects and JSON.parse() to read them back."),
                    ("Which method adds an item to the end of an array?",
                     ["push()", "pop()", "shift()", "slice()"], 0,
                     "push() adds to the end; pop() removes from the end."),
                    ("Which keyword waits for a promise inside an async function?",
                     ["wait", "await", "then", "yield"], 1,
                     "await pauses the async function until the promise settles."),
                ]),
                A("Final project: To-do list app", 30,
                  "Build a to-do list web app: add tasks, mark them done, delete them, and keep them after a page "
                  "reload using localStorage. Bonus: a filter for All / Active / Done. Upload your HTML, CSS and JS "
                  "files as a ZIP, or paste a link to the published app."),
            ]),
        ],
    },
    {
        "title": "Building Web Apps with Python & Django",
        "instructor": "jean", "category": "Web Development", "level": "Intermediate", "hours": 18, "price": 25000,
        "icon": "layers", "colors": ("#5b2a86", "#b07ce8"),
        "description": "Go from Python to a complete web application: models, views, templates, forms, user "
                       "accounts and publishing on PythonAnywhere.",
        "sections": [
            ("Django foundations", [
                V("What Django is and how it works", 9, [
                    "The request–response cycle",
                    "Models, views and templates",
                    "Why Django is called “batteries included”",
                ]),
                V("Setting up a project and app", 13),
                V("URLs and views", 12),
                V("Templates", 12),
                Q("Quiz: Django foundations", 7, [
                    ("Which file maps web addresses to views?",
                     ["models.py", "urls.py", "admin.py", "settings.py"], 1,
                     "urlpatterns in urls.py connect paths to views."),
                    ("What does a view return?",
                     ["A database table", "An HTTP response", "A CSS file", "A migration"], 1,
                     "A view receives a request and returns a response, often a rendered template."),
                    ("Which command starts the development server?",
                     ["python manage.py runserver", "python manage.py migrate",
                      "django start", "python server.py"], 0,
                     "runserver starts a local server at http://127.0.0.1:8000."),
                    ("In a template, how do you show the variable title?",
                     ["{% title %}", "{{ title }}", "<title>", "${title}"], 1,
                     "Double curly braces print a variable."),
                ]),
            ]),
            ("Data and forms", [
                V("Models and the database", 14, [
                    "Defining a model class",
                    "makemigrations and migrate",
                    "Querying with the ORM",
                ]),
                V("The Django admin", 10),
                V("Forms and validation", 13),
                Q("Quiz: Models and forms", 14, [
                    ("After changing a model, which two commands update the database?",
                     ["makemigrations then migrate", "runserver then test", "collectstatic then check", "startapp then shell"], 0,
                     "makemigrations writes the change; migrate applies it."),
                    ("Product.objects.filter(price__lt=1000) returns…",
                     ["One product", "Products cheaper than 1000", "Products dearer than 1000", "An error"], 1,
                     "__lt means “less than”."),
                    ("What protects a Django form from cross-site request forgery?",
                     ["{% csrf_token %}", "A captcha", "HTTPS only", "The admin"], 0,
                     "The CSRF token proves the form came from your own site."),
                    ("Where do you check if a submitted form’s data is valid?",
                     ["form.is_valid()", "form.save_all()", "request.valid", "model.check()"], 0,
                     "is_valid() runs all validation and fills form.cleaned_data."),
                ]),
            ]),
            ("Users and deployment", [
                V("User accounts: sign up and log in", 13),
                V("Static and media files", 9),
                R("Deploying to PythonAnywhere", 8,
                  "PythonAnywhere runs Django apps without managing a server.\n\n"
                  "- Push your code to GitHub, then clone it in a PythonAnywhere Bash console.\n"
                  "- Create a virtualenv and run pip install -r requirements.txt.\n"
                  "- On the Web tab, add a manual web app, set the virtualenv and edit the WSGI file.\n"
                  "- Set DEBUG to False, a secret key and ALLOWED_HOSTS.\n"
                  "- Run python manage.py migrate and collectstatic, then map /static/ to your staticfiles folder.\n"
                  "- Press Reload. To update later: git pull, migrate, collectstatic and Reload."),
                Q("Final quiz", 21, [
                    ("Which decorator lets only signed-in users open a view?",
                     ["@login_required", "@staff", "@private", "@csrf_exempt"], 0,
                     "login_required redirects anonymous visitors to the login page."),
                    ("What does collectstatic do?",
                     ["Deletes old files", "Copies all static files into STATIC_ROOT for the web server",
                      "Compresses the database", "Creates users"], 1,
                     "The web server then serves CSS, JS and images from one folder."),
                    ("Why must DEBUG be False in production?",
                     ["It makes the site faster to build", "Debug pages reveal sensitive information",
                      "Templates don’t work otherwise", "It is required by Python"], 1,
                     "Detailed error pages can expose settings and code to attackers."),
                    ("Which field type stores a price in whole Rwandan francs?",
                     ["CharField", "PositiveIntegerField", "BooleanField", "DateField"], 1,
                     "Whole numbers that can’t be negative fit PositiveIntegerField."),
                    ("Where do uploaded files from users go?",
                     ["STATIC_ROOT", "MEDIA_ROOT", "The templates folder", "settings.py"], 1,
                     "User uploads are media files; your own CSS and JS are static files."),
                ]),
                A("Final project: A small business web app", 35,
                  "Build a Django app for a small business, for example a shop catalogue, a booking system or a "
                  "stock tracker. It needs at least two models, the admin, a public list page, a detail page and a "
                  "form. Bonus: user accounts or deployment on PythonAnywhere. Upload your project as a ZIP "
                  "(without the virtualenv) or paste the GitHub link."),
            ]),
        ],
    },
    {
        "title": "Data Analysis with Excel",
        "instructor": "eric", "category": "Data", "level": "Intermediate", "hours": 9, "price": 20000,
        "icon": "chart", "colors": ("#0b5c66", "#2aa7b5"),
        "description": "Clean, analyse and visualise data with Excel formulas, PivotTables and charts — and turn "
                       "numbers into decisions.",
        "sections": [
            ("Preparing data", [
                V("Getting data into Excel", 8),
                V("Cleaning messy data", 12, [
                    "Removing duplicates and empty rows",
                    "Fixing text with TRIM, PROPER and Text to Columns",
                    "Consistent dates and numbers",
                ]),
                V("Tables and data types", 9),
                Q("Quiz: Preparing data", 7, [
                    ("Which function removes extra spaces from text?",
                     ["CLEAN", "TRIM", "LEFT", "UPPER"], 1,
                     "TRIM removes spaces at the start and end and doubles in between."),
                    ("Why format data as an Excel Table (Ctrl + T)?",
                     ["It prints faster", "Formulas and charts grow automatically with new rows",
                      "It locks the file", "It removes formulas"], 1,
                     "Tables expand with your data and make formulas easier to read."),
                    ("Your list has the same customer twice. Which tool helps?",
                     ["Remove Duplicates", "Freeze Panes", "Wrap Text", "Merge & Center"], 0,
                     "Data → Remove Duplicates deletes repeated rows."),
                    ("Dates stored as text cause problems because…",
                     ["They look ugly", "Excel can’t sort or calculate with them correctly",
                      "They use more colours", "They can’t be printed"], 1,
                     "Real dates are numbers behind the scenes, so they sort and calculate correctly."),
                ]),
            ]),
            ("Formulas & PivotTables", [
                V("Lookup formulas: XLOOKUP and VLOOKUP", 14),
                V("Conditional totals: SUMIFS and COUNTIFS", 12),
                V("Summarising with PivotTables", 14, [
                    "Rows, columns, values and filters",
                    "Grouping dates by month",
                    "Refreshing a PivotTable after new data",
                ]),
                Q("Quiz: Formulas & PivotTables", 14, [
                    ("Which function finds a product’s price from its code in another table?",
                     ["XLOOKUP", "SUM", "TODAY", "LEN"], 0,
                     "XLOOKUP (or VLOOKUP) looks up a value and returns a matching one."),
                    ("=SUMIFS(C:C, B:B, \"Kigali\") adds…",
                     ["All of column C", "Values in C where column B is Kigali", "The number of Kigali rows", "Nothing"], 1,
                     "SUMIFS adds the sum range where the criteria match."),
                    ("What is a PivotTable best for?",
                     ["Typing letters", "Summarising lots of rows quickly by category",
                      "Drawing pictures", "Sending email"], 1,
                     "PivotTables total and group data without formulas."),
                    ("You added new rows of data. What must you do to a PivotTable?",
                     ["Delete it", "Refresh it", "Print it", "Nothing ever"], 1,
                     "PivotTables update only when refreshed."),
                ]),
            ]),
            ("Charts & dashboards", [
                V("Choosing the right chart", 10, [
                    "Bar charts for comparing categories",
                    "Line charts for trends over time",
                    "Why pie charts are often a poor choice",
                ]),
                V("Building a one-page dashboard", 15),
                R("Telling a story with data", 6,
                  "A chart only helps if the reader understands the message.\n\n"
                  "- Write the conclusion as the chart title: “Sales grew 30% after the March promotion”.\n"
                  "- Remove clutter: gridlines, 3D effects and unnecessary colours.\n"
                  "- Use one highlight colour for the thing that matters, grey for the rest.\n"
                  "- Label values directly instead of making people read a legend.\n"
                  "- End with a recommendation: what should the business do next?"),
                Q("Final quiz", 21, [
                    ("Which chart best shows sales over twelve months?",
                     ["Pie chart", "Line chart", "Doughnut chart", "Table of text"], 1,
                     "Line charts show trends over time."),
                    ("A good chart title…",
                     ["Says “Chart 1”", "States the main message", "Is left empty", "Repeats the file name"], 1,
                     "Tell readers what to notice."),
                    ("Which function counts rows that meet a condition?",
                     ["COUNTIFS", "SUM", "AVERAGE", "CONCAT"], 0,
                     "COUNTIFS counts rows where all criteria match."),
                    ("Why avoid 3D charts?",
                     ["They are slow", "They distort the size of values", "Excel can’t print them", "They are paid"], 1,
                     "Perspective makes some values look bigger than they are."),
                    ("What makes a dashboard useful?",
                     ["As many charts as possible", "A few key numbers and charts that answer the business’s questions",
                      "Bright colours everywhere", "Raw data only"], 1,
                     "Focus on the decisions the reader needs to make."),
                ]),
                A("Final project: Sales dashboard", 30,
                  "Use the sample sales file from the lesson downloads (or your own data). Clean it, build a "
                  "PivotTable of sales by month and by product, and create a one-page dashboard with at least "
                  "three charts and three key numbers. Upload your Excel file and write two recommendations in the "
                  "comment box."),
            ]),
        ],
    },
    {
        "title": "Git & GitHub for Beginners",
        "instructor": "jean", "category": "Programming", "level": "Beginner", "hours": 4, "price": 0,
        "icon": "git", "colors": ("#9d1d5c", "#ef5f9b"),
        "description": "Track your code, undo mistakes and collaborate like a professional developer with Git "
                       "and GitHub.",
        "sections": [
            ("Version control basics", [
                V("Why developers use Git", 6),
                V("Installing Git and your first repository", 10, [
                    "Installing Git and setting your name and email",
                    "git init and git status",
                    "Ignoring files with .gitignore",
                ]),
                V("Commits: saving snapshots", 11),
                Q("Quiz: Git basics", 7, [
                    ("What is a commit?",
                     ["A saved snapshot of your project", "A deleted file", "A web page", "A password"], 0,
                     "Each commit records the state of your files with a message."),
                    ("Which command shows changed and staged files?",
                     ["git status", "git push", "git clone", "git log --all"], 0,
                     "git status tells you what has changed and what will be committed."),
                    ("Which command stages a file for the next commit?",
                     ["git add file.py", "git save file.py", "git commit file.py", "git stage --all-now"], 0,
                     "git add moves changes into the staging area."),
                    ("What is .gitignore for?",
                     ["Listing files Git should not track, such as secrets or virtualenvs",
                      "Deleting the repository", "Hiding commits", "Ignoring errors"], 0,
                     "Keep passwords, .env files and generated folders out of Git."),
                ]),
            ]),
            ("Working with GitHub", [
                V("Pushing code to GitHub", 10),
                V("Branches and merging", 12, [
                    "Why work on a branch",
                    "git switch -c and git merge",
                    "Fixing a simple merge conflict",
                ]),
                V("Pull requests and code review", 10),
                R("Writing good commit messages", 5,
                  "Your commit history is a diary of the project. Future you will thank present you.\n\n"
                  "- Write a short summary in the imperative: “Add login form”, not “Added stuff”.\n"
                  "- Keep it under about 50 characters, then add details on the next lines if needed.\n"
                  "- One logical change per commit makes it easy to review and to undo.\n"
                  "- Never commit passwords or secret keys. If you do, change them immediately."),
                Q("Final quiz", 14, [
                    ("Which command sends your commits to GitHub?",
                     ["git push", "git pull", "git fetch --dry", "git send"], 0,
                     "push uploads local commits to the remote repository."),
                    ("Which command gets the latest changes from GitHub?",
                     ["git pull", "git push", "git init", "git add"], 0,
                     "pull downloads and merges new commits."),
                    ("Why use a branch for a new feature?",
                     ["It is faster to type", "You can work without breaking the main code",
                      "Branches are required by GitHub", "It deletes old commits"], 1,
                     "Merge the branch only when the feature is ready."),
                    ("What is a pull request?",
                     ["A request to download Git", "A proposal to merge changes, with review and discussion",
                      "An error message", "A backup"], 1,
                     "Pull requests let teammates review code before it is merged."),
                    ("Which commit message is best?",
                     ["update", "fix", "Add password reset email", "asdf"], 2,
                     "It says exactly what the commit does."),
                ]),
            ]),
        ],
    },
    {
        "title": "Graphic Design with Canva",
        "instructor": "aline", "category": "Design", "level": "Beginner", "hours": 6, "price": 12000,
        "icon": "pen", "colors": ("#be185d", "#fb7185"),
        "description": "Design professional posters, social media posts and presentations with Canva — no design "
                       "experience needed.",
        "sections": [
            ("Design basics", [
                V("Principles of good design", 10, [
                    "Contrast, alignment, repetition and proximity",
                    "Using white space",
                    "Creating a clear visual hierarchy",
                ]),
                V("Colour, fonts and layout", 11),
                V("Getting started with Canva", 9),
                Q("Quiz: Design basics", 7, [
                    ("What is “white space” in design?",
                     ["Only the colour white", "Empty space that gives elements room to breathe",
                      "A mistake", "The page border"], 1,
                     "Space makes a design calmer and easier to read."),
                    ("How many font families should a simple poster use?",
                     ["One or two", "Five", "As many as possible", "Ten"], 0,
                     "One or two fonts keep the design consistent."),
                    ("Which has the best contrast for reading?",
                     ["Yellow text on white", "Dark blue text on white", "Grey text on grey", "Red text on pink"], 1,
                     "Strong contrast between text and background makes reading easy."),
                    ("Visual hierarchy means…",
                     ["Everything is the same size", "The most important information stands out first",
                      "Using only pictures", "Centering everything"], 1,
                     "Size, weight and colour guide the eye in order of importance."),
                ]),
            ]),
            ("Designing for real projects", [
                V("Social media posts that stand out", 11),
                V("Posters and flyers", 10),
                V("Logos and brand kits", 12, [
                    "What a brand kit contains",
                    "Choosing brand colours and fonts",
                    "Designing a simple, readable logo",
                ]),
                R("Exporting for print and web", 5,
                  "Choose the right file type when you download from Canva.\n\n"
                  "- PNG: sharp images for social media and the web, supports transparent backgrounds.\n"
                  "- JPG: smaller files for photos.\n"
                  "- PDF Print: for printers. Turn on crop marks and bleed so nothing important is cut off.\n"
                  "- MP4: for animated designs and short videos.\n\n"
                  "Check sizes: an Instagram post is 1080 × 1080 px, an A4 poster is 210 × 297 mm."),
                Q("Final quiz", 14, [
                    ("Which file type should you send to a printer?",
                     ["PNG", "PDF Print", "MP4", "GIF"], 1,
                     "PDF Print keeps quality and supports bleed and crop marks."),
                    ("What is a brand kit?",
                     ["A box of stickers", "A set of colours, fonts and logos used consistently",
                      "A Canva subscription", "A printing machine"], 1,
                     "Using the same kit everywhere makes a business recognisable."),
                    ("Which format keeps a logo’s background transparent?",
                     ["JPG", "PNG", "PDF Standard", "DOCX"], 1,
                     "PNG supports transparency; JPG does not."),
                    ("A social media post should…",
                     ["Contain lots of small text", "Have one clear message and a call to action",
                      "Use every colour available", "Avoid pictures"], 1,
                     "People scroll quickly: one message, big and clear."),
                    ("What does “bleed” mean in printing?",
                     ["Ink running out", "Extra background beyond the trim edge so no white edges show",
                      "A red colour", "A blurry image"], 1,
                     "Bleed covers small cutting differences at the printer."),
                ]),
                A("Final project: Brand kit for a small business", 21,
                  "Create a brand kit for a real or imaginary small business: a logo, two brand colours, two fonts, "
                  "one social media post and one A5 flyer, all using the kit. Upload a PDF with everything, or "
                  "paste a view-only Canva link in the comment box."),
            ]),
        ],
    },
]


def seed(apps):
    """Create the catalogue with historical models (safe inside a migration)."""
    from django.utils.text import slugify

    Instructor = apps.get_model("academy", "Instructor")
    Course = apps.get_model("academy", "Course")
    Section = apps.get_model("academy", "Section")
    Lesson = apps.get_model("academy", "Lesson")
    Question = apps.get_model("academy", "Question")
    if Course.objects.exists():
        return

    instructors = {
        key: Instructor.objects.create(name=name, headline=headline)
        for key, (name, headline) in INSTRUCTORS.items()
    }
    for position, data in enumerate(COURSES, start=1):
        course = Course.objects.create(
            title=data["title"], slug=slugify(data["title"])[:80], category=data["category"],
            level=data["level"], instructor=instructors[data["instructor"]], description=data["description"],
            hours=data["hours"], price=data["price"], icon=data["icon"],
            color_from=data["colors"][0], color_to=data["colors"][1], display_order=position,
        )
        for s_order, (section_title, lessons) in enumerate(data["sections"], start=1):
            section = Section.objects.create(course=course, title=section_title, order=s_order)
            for l_order, item in enumerate(lessons, start=1):
                item = dict(item)
                questions = item.pop("questions", [])
                lesson = Lesson.objects.create(section=section, order=l_order, **item)
                Question.objects.bulk_create([
                    Question(
                        lesson=lesson, text=text, order=q_order, correct=answer + 1, explanation=explanation,
                        **{f"option_{n}": option for n, option in enumerate(options, start=1)},
                    )
                    for q_order, (text, options, answer, explanation) in enumerate(questions, start=1)
                ])
