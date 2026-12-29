"""
Name variants used in Grid-India PSP reports -> one clean state record.
If a new/unknown name appears, the parser logs it so you can add it here.
"""

# code: (clean name, region, is_state_or_ut)
STATES = {
    # Northern Region
    "PB": ("Punjab", "NR", True), "HR": ("Haryana", "NR", True),
    "RJ": ("Rajasthan", "NR", True), "DL": ("Delhi", "NR", True),
    "UP": ("Uttar Pradesh", "NR", True), "UK": ("Uttarakhand", "NR", True),
    "HP": ("Himachal Pradesh", "NR", True),
    "JK": ("J&K and Ladakh", "NR", True), "CH": ("Chandigarh", "NR", True),
    # Western Region
    "CG": ("Chhattisgarh", "WR", True), "GJ": ("Gujarat", "WR", True),
    "MP": ("Madhya Pradesh", "WR", True), "MH": ("Maharashtra", "WR", True),
    "GA": ("Goa", "WR", True), "DD": ("DNH and DD", "WR", True),
    # Southern Region
    "AP": ("Andhra Pradesh", "SR", True), "TG": ("Telangana", "SR", True),
    "KA": ("Karnataka", "SR", True), "KL": ("Kerala", "SR", True),
    "TN": ("Tamil Nadu", "SR", True), "PY": ("Puducherry", "SR", True),
    # Eastern Region
    "BR": ("Bihar", "ER", True), "JH": ("Jharkhand", "ER", True),
    "OD": ("Odisha", "ER", True), "WB": ("West Bengal", "ER", True),
    "SK": ("Sikkim", "ER", True), "DVC": ("DVC", "ER", False),
    # North-Eastern Region
    "AR": ("Arunachal Pradesh", "NER", True), "AS": ("Assam", "NER", True),
    "MN": ("Manipur", "NER", True), "ML": ("Meghalaya", "NER", True),
    "MZ": ("Mizoram", "NER", True), "NL": ("Nagaland", "NER", True),
    "TR": ("Tripura", "NER", True),
}

# lower-case spelling seen in reports -> code
ALIASES = {
    "punjab": "PB", "haryana": "HR", "rajasthan": "RJ", "delhi": "DL",
    "up": "UP", "uttar pradesh": "UP", "uttarakhand": "UK", "uttaranchal": "UK",
    "hp": "HP", "himachal pradesh": "HP",
    "j&k(ut) & ladakh(ut)": "JK", "j&k & ladakh": "JK", "j&k": "JK",
    "jammu & kashmir": "JK", "chandigarh": "CH",
    "chhattisgarh": "CG", "gujarat": "GJ", "mp": "MP", "madhya pradesh": "MP",
    "maharashtra": "MH", "goa": "GA", "dnhddpdcl": "DD", "dnh & dd": "DD",
    "andhra pradesh": "AP", "telangana": "TG", "karnataka": "KA",
    "kerala": "KL", "tamil nadu": "TN", "tamilnadu": "TN",
    "puducherry": "PY", "pondicherry": "PY",
    "bihar": "BR", "jharkhand": "JH", "odisha": "OD", "orissa": "OD",
    "west bengal": "WB", "sikkim": "SK", "dvc": "DVC",
    "arunachal pradesh": "AR", "assam": "AS", "manipur": "MN",
    "meghalaya": "ML", "mizoram": "MZ", "nagaland": "NL", "tripura": "TR",
    "j&k(ut) &": "JK", "andhra": "AP", "arunachal": "AR",

}


def normalise_name(raw):
    """'  Madhya  Pradesh ' -> 'MP'.  Returns None if not a known state."""
    if raw is None:
        return None
    key = " ".join(str(raw).split()).lower()
    return ALIASES.get(key)