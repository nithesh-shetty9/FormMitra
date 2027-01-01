"""Reference lists for extraction. Extend these as real usage shows gaps."""

STATES = {
    name: name for name in (
        "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat",
        "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh",
        "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan",
        "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
        "Delhi", "Puducherry", "Chandigarh", "Ladakh", "Jammu and Kashmir", "Lakshadweep",
        "Andaman and Nicobar Islands", "Dadra and Nagar Haveli and Daman and Diu",
    )
} | {"Tamilnadu": "Tamil Nadu", "Orissa": "Odisha", "Pondicherry": "Puducherry", "Telengana": "Telangana"}

_CITIES = """
Bengaluru|Bangalore; Mysuru|Mysore; Mangaluru|Mangalore; Hubballi|Hubli; Dharwad; Belagavi|Belgaum;
Kalaburagi|Gulbarga; Davanagere; Ballari|Bellary; Shivamogga|Shimoga; Tumakuru|Tumkur; Udupi; Hassan;
Mandya; Bidar; Vijayapura|Bijapur; Raichur; Chikkamagaluru; Karwar; Hyderabad; Secunderabad; Warangal;
Nizamabad; Karimnagar; Khammam; Visakhapatnam|Vizag; Vijayawada; Guntur; Nellore; Tirupati; Kurnool;
Rajahmundry; Kakinada; Anantapur; Kadapa; Chennai|Madras; Coimbatore; Madurai; Tiruchirappalli|Trichy;
Salem; Tirunelveli; Erode; Vellore; Thanjavur; Thoothukudi|Tuticorin; Tiruppur; Kanchipuram; Hosur;
Thiruvananthapuram|Trivandrum; Kochi|Cochin; Kozhikode|Calicut; Thrissur; Kollam; Kannur; Kottayam;
Palakkad; Alappuzha|Alleppey; Malappuram; Kasaragod; Mumbai; Pune; Delhi; New Delhi; Kolkata;
Ahmedabad; Jaipur; Lucknow; Bhopal; Indore; Nagpur; Surat; Patna; Chandigarh; Puducherry|Pondicherry
"""

# Keys are every accepted spelling. The spoken spelling is kept as the value on purpose.
CITIES = {alias.strip() for group in _CITIES.split(";") for alias in group.split("|")}

OCCUPATIONS = (
    "software engineer", "software developer", "civil engineer", "mechanical engineer", "engineer",
    "developer", "school teacher", "teacher", "professor", "lecturer", "student", "doctor", "nurse",
    "pharmacist", "farmer", "agriculturist", "driver", "auto driver", "shopkeeper", "shop owner",
    "business owner", "businessman", "businesswoman", "accountant", "lawyer", "advocate", "police officer",
    "police constable", "clerk", "manager", "electrician", "plumber", "carpenter", "tailor", "mechanic",
    "homemaker", "housewife", "labourer", "laborer", "daily wage worker", "government employee",
    "private employee", "bank employee", "designer", "cook", "chef", "fisherman", "weaver", "retired",
    "self-employed", "self employed", "unemployed",
)

# Accepted spelling -> name written on the form.
CROPS = {
    "paddy": "Paddy", "rice": "Paddy", "ragi": "Ragi", "finger millet": "Ragi", "maize": "Maize",
    "corn": "Maize", "jowar": "Jowar", "sorghum": "Jowar", "wheat": "Wheat", "sugarcane": "Sugarcane",
    "sugar cane": "Sugarcane", "cotton": "Cotton", "groundnut": "Groundnut", "peanut": "Groundnut",
    "sunflower": "Sunflower", "tomato": "Tomato", "tomatoes": "Tomato", "onion": "Onion", "onions": "Onion",
    "chilli": "Chilli", "chillies": "Chilli", "turmeric": "Turmeric", "arecanut": "Arecanut",
    "areca nut": "Arecanut", "coconut": "Coconut", "coconuts": "Coconut", "coffee": "Coffee",
    "banana": "Banana", "bananas": "Banana", "mango": "Mango", "mangoes": "Mango", "red gram": "Red gram",
    "bengal gram": "Bengal gram",
}
