"""Generate balanced customer support training data and held-out evaluation sets."""
import csv
import json
import random
from pathlib import Path

random.seed(42)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

CATEGORY_SEEDS = {
    "Billing": [
        "I was charged twice for my subscription this morning, please process a refund immediately.",
        "Hello team, I noticed an unauthorized charge on my credit card statement from your service. Please reverse it.",
        "I cancelled my membership last week but was still billed for this month. Kindly refund my money.",
        "Can you send me the invoice and tax receipt for my last annual payment? I need it for company accounting.",
        "My payment failed at checkout with an insufficient funds error even though my card balance is fine.",
        "Why did my monthly subscription fee increase from 15 dollars to 25 dollars without any notification?",
        "I need to dispute a charge of 49 dollars on my banking statement that I did not authorize.",
        "Please update my payment method on file, my current visa card has expired.",
        "How do I claim a full refund for an unused subscription plan within the 30-day money back guarantee?",
        "I tried paying through paypal but the transaction got declined and the amount was deducted anyway.",
        "There is a duplicate billing issue on my account for invoice number INV-9841. Please check.",
        "Can I switch from monthly billing to annual billing to get the discounted rate?",
        "My auto-renew was supposed to be disabled but I was still charged yesterday.",
        "I need an updated invoice with my company VAT number added to the header.",
        "I made a payment two days ago but my account still says payment pending. Please fix this.",
        "Where can I view my complete billing history and download past payment receipts?",
        "I requested a refund five days ago and still have not received the funds in my bank account.",
        "I was overcharged by 20 dollars due to a glitch with the promo code during checkout.",
        "Can you please cancel my recurring subscription immediately and stop all future charges?",
        "My credit card was declined multiple times during renewal. Can you retry the payment?",
        "I want to apply a discount coupon code that was sent to my email but the billing page does not accept it.",
        "The payment system deducted money three times while trying to renew my annual subscription.",
        "Kindly issue a refund for order 49201 since the service was not activated as promised.",
        "My company requires a formal quote and proforma invoice before we can wire the annual subscription payment.",
        "I need a refund because my card was debited twice for the same transaction.",
    ],
    "Technical Issue": [
        "The mobile app keeps crashing every time I tap on the settings tab on iOS 18.",
        "I am getting a 500 internal server error whenever I try to upload my profile documents.",
        "The website dashboard is extremely slow and keeps timing out when loading client records.",
        "I found a major bug where clicking submit forms causes an infinite loading spinner.",
        "The desktop application freezes on startup and will not launch even after restarting my PC.",
        "My data sync has stopped working between my phone and the web app since the last update.",
        "I am seeing a 404 page not found error whenever I click the project report download link.",
        "The video player in the portal does not play audio on Google Chrome and Firefox browsers.",
        "An unexpected API error code ERR_CONN_RESET appeared while saving my project configuration.",
        "The export to CSV feature is broken and generates an empty 0-byte file every time.",
        "Real-time notifications are not being received on my Android device despite all permissions enabled.",
        "Search functionality is completely unresponsive and yields zero results for any keyword.",
        "The system logs me out automatically every two minutes with a session expired error.",
        "I cannot connect my third-party integration via webhook because the SSL handshake fails.",
        "The screen goes completely blank white when switching to dark mode in the browser.",
        "Whenever I import large data files the application runs out of memory and crashes.",
        "The print preview dialog throws an unhandled exception and terminates the process.",
        "My dashboard widgets show NaN values instead of the actual statistics after the maintenance.",
        "The microphone and camera test fails in the web app during live onboarding.",
        "Database connection timeout error keeps popping up on the analytics screen.",
        "The latest software update broke the sync feature and now all my offline data has vanished.",
        "Getting a network timeout error when connecting through our corporate VPN proxy.",
        "The buttons on the checkout screen are unresponsive and cannot be clicked on mobile Safari.",
        "Images uploaded to the gallery appear distorted and corrupted with pixel artifacts.",
        "The application throws a script error on line 42 when loading custom dashboard templates.",
    ],
    "Account Access": [
        "I forgot my account password and the password reset link is not arriving in my inbox.",
        "My account has been locked after three incorrect login attempts. How can I unlock it?",
        "I lost my phone and cannot receive the 2FA two-factor authentication OTP code to sign in.",
        "I need to change the primary email address linked to my account because my old email is deactivated.",
        "I suspect my account was compromised or hacked because I received a login alert from an unknown location.",
        "Can you help me reset my security questions? I no longer remember the answers I set years ago.",
        "I am unable to login with Google SSO single sign-on, it gives an unauthorized user message.",
        "How can I transfer ownership and administrative rights of our team account to another user?",
        "The verification SMS with the one-time passcode OTP is not arriving to my registered mobile number.",
        "My account appears to be suspended for terms of service review. Please reactivate my profile.",
        "I want to enable biometric login with Face ID on my phone but the security toggle is grayed out.",
        "I need to merge two separate customer accounts into a single master profile.",
        "The verification link in my confirmation email says token has expired. Please resend a fresh link.",
        "I cannot log in because it says user does not exist even though I have an active subscription.",
        "How do I revoke access from active sessions and devices that I do not recognize?",
        "I changed my phone number and now I am completely locked out of receiving SMS authentication codes.",
        "Can support manually verify my identity with a government ID so I can regain access to my account?",
        "I forgot both my username and the email I used when registering. Can you look me up by phone?",
        "I am getting an invalid credentials error even though I am 100 percent sure my password is correct.",
        "Please delete my account and erase all my personal data in compliance with privacy regulations.",
        "My teammate left the company and we need to reset the master admin credentials urgently.",
        "The password reset email keeps landing in spam and the link inside expires before I can click it.",
        "Why does the login screen say account suspended when my payments are up to date?",
        "I need to change my login username and update my contact details.",
        "Getting a session security token mismatch error when attempting to authenticate on iOS.",
    ],
    "Delivery": [
        "My package was marked as delivered yesterday but I never received it at my front door.",
        "The tracking status has been stuck on transit for over five days without any movement.",
        "I received the wrong item in my package. I ordered blue running shoes but got red boots.",
        "My order arrived completely damaged with broken glass inside the box. I need a replacement.",
        "Can I change my delivery shipping address before the package is dispatched from the warehouse?",
        "What is the expected delivery date for order number ORD-7729? It has been over a week.",
        "The courier driver left a notice stating delivery failed because nobody was home, but I was here all day.",
        "Part of my order is missing from the package. Only two of three items were delivered.",
        "How do I schedule a specific delivery time slot for my upcoming parcel?",
        "I need expedited express shipping for my order because I need it before Friday.",
        "The tracking link provided in the confirmation email leads to an invalid carrier page.",
        "My shipment was returned to the sender by the postal service due to an incomplete address.",
        "Can I instruct the delivery driver to leave the parcel with my neighbor or at the back porch?",
        "I want to initiate a return and get a prepaid shipping return label for my received order.",
        "Customs clearance has placed a hold on my international shipment. What paperwork is required?",
        "The package was delivered to the wrong street address according to the delivery photo proof.",
        "Why was my delivery delayed when I paid extra fees for guaranteed next-day air shipping?",
        "Can I pick up my parcel directly from the local courier sorting facility instead of home delivery?",
        "The outer box was opened and crushed, and several valuable components inside were missing.",
        "I ordered perishable goods and the delivery is already three days late, so the items are spoiled.",
        "The delivery carrier marked package as handed to resident but nobody received anything at my house.",
        "Can you provide the phone number or direct contact info for the local courier handling my delivery?",
        "I need to hold my shipment at the depot because I will be out of town on the scheduled delivery date.",
        "The package arrived soaking wet in the rain because the driver left it uncovered on the lawn.",
        "Tracking states shipment is on hold due to address discrepancy. How can I confirm my apartment number?",
    ],
    "General Enquiry": [
        "What are the key feature differences between your Starter, Professional, and Enterprise plans?",
        "Do you offer special discounts or pricing plans for non-profit organizations and students?",
        "What are your customer support operating business hours and weekend availability?",
        "Where can I read your comprehensive privacy policy and terms of service documentation?",
        "Does your software support multi-language interfaces such as Spanish, French, and German?",
        "Can I schedule a live product demonstration with one of your sales representatives?",
        "What is your standard return and warranty policy for hardware accessories?",
        "Is there an affiliate or referral partner program available for agency clients?",
        "Can your service be deployed on-premise in our private cloud infrastructure?",
        "Do you offer training sessions or onboarding webinars for new corporate teams?",
        "Where is your company corporate headquarters located and how can we contact headquarters?",
        "Does your platform comply with SOC2, ISO 27001, and HIPAA data security standards?",
        "What is the maximum number of team members supported on the standard business plan?",
        "Can I export all my data if I decide to discontinue using the platform in the future?",
        "Are there any upcoming webinars or user conferences scheduled for this quarter?",
        "How frequently do you release product updates and where can I view the public release notes?",
        "Do you provide API documentation and software development kits for Python and Node.js?",
        "What payment options do you support? Do you accept ACH bank transfers and purchase orders?",
        "Can we request custom feature developments or integrations tailored to our workflow?",
        "Is there a free trial period available so our team can evaluate the tool before buying?",
        "Could you provide a copy of your vendor security assessment and SOC2 compliance report?",
        "What is the policy regarding data retention after a free trial period expires?",
        "Do you have any case studies showing how healthcare companies utilize your software?",
        "Can multiple users collaborate on the same workspace simultaneously in real-time?",
        "How do I sign up for the developer beta testing program for upcoming releases?",
    ]
}

GREETINGS = [
    "Hello support team, ",
    "Hi there, ",
    "Good day, ",
    "Hey guys, so basically ",
    "To customer care, ",
    "Dear support staff, ",
    "Please help me out, ",
    "I have an urgent query: ",
]

CLOSINGS = [
    " Please advise on the next steps.",
    " Thanks for your prompt assistance.",
    " Looking forward to hearing back from you.",
    " Let me know how to resolve this.",
    " I appreciate your time and help.",
    " Kindly get back to me as soon as possible.",
]

# Generate perfectly balanced dataset
BALANCED_TICKETS = []

for category, seed_texts in CATEGORY_SEEDS.items():
    # Base seed tickets
    for text in seed_texts:
        BALANCED_TICKETS.append((category, text))

    # Add realistic variations with greetings and closings
    for text in seed_texts:
        g = random.choice(GREETINGS)
        c = random.choice(CLOSINGS)
        # Create variation
        v_text = f"{g}{text[0].lower() + text[1:]}{c}"
        BALANCED_TICKETS.append((category, v_text))

random.shuffle(BALANCED_TICKETS)

print(f"Total balanced tickets generated: {len(BALANCED_TICKETS)}")
from collections import Counter
print("Class counts:", Counter(cat for cat, _ in BALANCED_TICKETS))

csv_path = DATA_DIR / "support_tickets.csv"
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["category", "text"])
    for cat, text in BALANCED_TICKETS:
        writer.writerow([cat, text])

print(f"Saved dataset to {csv_path}")

TYPO_EVAL_SET = [
    {
        "id": 1,
        "raw_text": "my paymnet failed at chekout and i cant recieve my refund for invioce 1024",
        "expected_clean": "my payment failed at checkout and i cant receive my refund for invoice 1024",
        "target_category": "Billing",
        "expected_department": "Finance & Billing Support",
        "typos": ["paymnet", "chekout", "recieve", "invioce"],
        "corrections": {"paymnet": "payment", "chekout": "checkout", "recieve": "receive", "invioce": "invoice"}
    },
    {
        "id": 2,
        "raw_text": "the mobil app keeps crashin whenevr i open setings on my iphon",
        "expected_clean": "the mobile app keeps crashing whenever i open settings on my iphone",
        "target_category": "Technical Issue",
        "expected_department": "Engineering & Technical Support",
        "typos": ["mobil", "crashin", "whenevr", "setings", "iphon"],
        "corrections": {"mobil": "mobile", "crashin": "crashing", "whenevr": "whenever", "setings": "settings", "iphon": "iphone"}
    },
    {
        "id": 3,
        "raw_text": "i forgot my passwrd and the reset mesage is not arivin in my inbx",
        "expected_clean": "i forgot my password and the reset message is not arriving in my inbox",
        "target_category": "Account Access",
        "expected_department": "Account Security & Identity Team",
        "typos": ["passwrd", "mesage", "arivin", "inbx"],
        "corrections": {"passwrd": "password", "mesage": "message", "arivin": "arriving", "inbx": "inbox"}
    },
    {
        "id": 4,
        "raw_text": "my pacakge was suposed to arriv yestarday but the trackng shows delayed",
        "expected_clean": "my package was supposed to arrive yesterday but the tracking shows delayed",
        "target_category": "Delivery",
        "expected_department": "Logistics & Fulfillment Team",
        "typos": ["pacakge", "suposed", "arriv", "yestarday", "trackng"],
        "corrections": {"pacakge": "package", "suposed": "supposed", "arriv": "arrive", "yestarday": "yesterday", "trackng": "tracking"}
    },
    {
        "id": 5,
        "raw_text": "wat are the pricin plans and featur difrences for anual subcription",
        "expected_clean": "what are the pricing plans and feature differences for annual subscription",
        "target_category": "General Enquiry",
        "expected_department": "Customer Care & General Services",
        "typos": ["wat", "pricin", "featur", "difrences", "anual", "subcription"],
        "corrections": {"wat": "what", "pricin": "pricing", "featur": "feature", "difrences": "differences", "anual": "annual", "subcription": "subscription"}
    },
    {
        "id": 6,
        "raw_text": "Hey so basically I was having breakfast and checked my card and noticed an unkown charge of $45 for subcription renewl that i did not authroize, please cancil this immediately and refund my money.",
        "expected_clean": "Hey so basically I was having breakfast and checked my card and noticed an unknown charge of $45 for subscription renewal that i did not authorize, please cancel this immediately and refund my money.",
        "target_category": "Billing",
        "expected_department": "Finance & Billing Support",
        "typos": ["unkown", "subcription", "renewl", "authroize", "cancil"],
        "corrections": {"unkown": "unknown", "subcription": "subscription", "renewl": "renewal", "authroize": "authorize", "cancil": "cancel"}
    },
    {
        "id": 7,
        "raw_text": "sever internal errror 500 when uploding large files to the cloud dashbord",
        "expected_clean": "server internal error 500 when uploading large files to the cloud dashboard",
        "target_category": "Technical Issue",
        "expected_department": "Engineering & Technical Support",
        "typos": ["sever", "errror", "uploding", "dashbord"],
        "corrections": {"sever": "server", "errror": "error", "uploding": "uploading", "dashbord": "dashboard"}
    },
    {
        "id": 8,
        "raw_text": "the delivry corier left the pakage in the rain and now the item is damagd",
        "expected_clean": "the delivery courier left the package in the rain and now the item is damaged",
        "target_category": "Delivery",
        "expected_department": "Logistics & Fulfillment Team",
        "typos": ["delivry", "corier", "pakage", "damagd"],
        "corrections": {"delivry": "delivery", "corier": "courier", "pakage": "package", "damagd": "damaged"}
    }
]

eval_path = DATA_DIR / "typo_eval_set.json"
with open(eval_path, "w", encoding="utf-8") as f:
    json.dump(TYPO_EVAL_SET, f, indent=2)

print(f"Saved typo eval set to {eval_path}")
