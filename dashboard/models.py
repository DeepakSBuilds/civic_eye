import re
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User

# --- 1. CONFIGURATION: EXTENSIVE PINCODE MAPPING ---
PINCODE_TO_WARD = {
    # --- CENTRAL BENGALURU ---
    '560001': 'Ward 110 - Sampangiram Nagar',     # MG Road / Cubbon Park
    '560002': 'Ward 119 - Dharmaraya Swamy Temple', # City Market / KR Market
    '560009': 'Ward 94 - Gandhi Nagar',           # Majestic / KG Road
    '560020': 'Ward 142 - Sunkenahalli',          # Seshadripuram
    '560025': 'Ward 111 - Shantala Nagar',        # Richmond Town / Langford Town
    '560027': 'Ward 117 - Shanthi Nagar',         # Wilson Garden / Shanthi Nagar
    '560042': 'Ward 112 - Domlur',                # Domlur / Ulsoor Lake
    '560051': 'Ward 92 - Shivaji Nagar',          # Shivajinagar / Cantonment
    '560052': 'Ward 93 - Vasanth Nagar',          # Vasanth Nagar / Cunningham Road
    '560053': 'Ward 109 - Chickpete',# Chickpete / Cottonpete
    '560022': 'Ward 109 - Chickpete',
    # --- NORTH BENGALURU ---
    '560003': 'Ward 45 - Malleshwaram',           # Malleshwaram
    '560006': 'Ward 21 - Hebbal',                 # Hebbal / JC Nagar
    '560012': 'Ward 17 - J. P. Park',             # Mathikere / IISc
    '560013': 'Ward 16 - Jalahalli',              # Jalahalli East
    '560015': 'Ward 13 - Mallasandra',            # Jalahalli West
    '560024': 'Ward 21 - Hebbal',                 # Hebbal Kempapura
    '560032': 'Ward 33 - Manorayanapalya',        # RT Nagar
    '560045': 'Ward 23 - Nagavara',               # Nagavara / Arabic College
    '560054': 'Ward 12 - Shettyhalli',            # Mathikere / MS Ramaiah
    '560055': 'Ward 37 - Yeshwanthpura',          # Yeshwanthpur Industrial Area
    '560064': 'Ward 4 - Yelahanka Satellite Town',# Yelahanka
    '560065': 'Ward 7 - Byatarayanapura',         # GKVK / Sahakara Nagar
    '560092': 'Ward 6 - Thanisandra',             # Kodigehalli / Sahakara Nagar
    '560094': 'Ward 19 - Sanjaynagar',            # Sanjaynagar / RMV 2nd Stage
    '560097': 'Ward 9 - Vidyaranyapura',          # Vidyaranyapura
    '560049': 'Ward 82 - Mahadevapura',

    # --- SOUTH BENGALURU ---
    '560004': 'Ward 154 - Basavanagudi',          # Basavanagudi / Gandhi Bazaar
    '560011': 'Ward 153 - Jayanagar',             # Jayanagar 3rd Block
    '560019': 'Ward 154 - Basavanagudi',          # Hanumanth Nagar / NR Colony
    '560028': 'Ward 156 - Srinagar',              # Thyagarajanagar
    '560041': 'Ward 168 - Pattabhiram Nagar',     # Jayanagar 9th Block
    '560050': 'Ward 162 - Girinagar',             # Girinagar / Ashok Nagar
    '560061': 'Ward 166 - Kari Sandra',           # Subramanyapura
    '560062': 'Ward 184 - Uttarahalli',           # Uttarahalli / Vasanthapura
    '560068': 'Ward 172 - Madivala',              # Madivala / BTM 1st Stage
    '560069': 'Ward 169 - Byrasandra',            # Jayanagar 4th T Block
    '560070': 'Ward 182 - Padmanabha Nagar',      # Banashankari 2nd Stage
    '560076': 'Ward 176 - BTM Layout',            # BTM Layout 2nd Stage
    '560078': 'Ward 177 - JP Nagar',              # JP Nagar 6th Phase
    '560085': 'Ward 161 - Hosakerehalli',         # Banashankari 3rd Stage
    '560082': 'Ward 181 - Kumaraswamy Layout',    # Kumaraswamy Layout
    '560111': 'Ward 144 - Siddapura',             # Jayanagar 1st Block
    '560112': 'Ward 40 - Dodda Bidarakallu',

    # --- EAST BENGALURU ---
    '560005': 'Ward 78 - Pulikeshi Nagar',        # Frazer Town
    '560007': 'Ward 114 - Agarwal',               # Agram / Command Hospital
    '560008': 'Ward 89 - Jogupalya',              # Ulsoor / Halasuru
    '560016': 'Ward 26 - Ramamurthy Nagar',       # Ramamurthy Nagar / Dooravani Nagar
    '560017': 'Ward 112 - Domlur',                # Old Airport Road
    '560033': 'Ward 27 - Banaswadi',              # Maruthi Seva Nagar
    '560036': 'Ward 52 - KR Puram',               # KR Puram / Devasandra
    '560037': 'Ward 86 - Marathahalli',           # Marathahalli / Kundalahalli
    '560038': 'Ward 80 - Hoysala Nagar',          # Indiranagar
    '560043': 'Ward 25 - Horamavu',               # Banaswadi / Kalyan Nagar
    '560048': 'Ward 82 - Garudachar Palya',       # Mahadevapura / Hoodi
    '560066': 'Ward 84 - Hagadur',                # Whitefield / Immadihalli
    '560067': 'Ward 83 - Kadugodi',               # Kadugodi / Channasandra
    '560075': 'Ward 57 - C.V. Raman Nagar',       # CV Raman Nagar
    '560084': 'Ward 29 - Kacharkanahalli',        # Lingarajapuram / St. Thomas Town
    '560093': 'Ward 57 - C.V. Raman Nagar',       # GM Palya / Byrasandra
    '560098': 'Ward 160 - Rajarajeshwari Nagar',  # RR Nagar

    # --- WEST BENGALURU ---
    '560010': 'Ward 99 - Rajaji Nagar',           # Rajajinagar
    '560018': 'Ward 140 - Chamrajapet',           # Chamrajapet
    '560021': 'Ward 96 - Okalipuram',             # Srirampura
    '560023': 'Ward 108 - Srirama Mandir',        # Magadi Road
    '560026': 'Ward 134 - Bapuji Nagar',          # Mysore Road / Deepanjali Nagar
    '560039': 'Ward 131 - Nayandahalli',          # Nayandahalli
    '560040': 'Ward 123 - Vijayanagar',           # Vijayanagar / Chandra Layout
    '560056': 'Ward 129 - Jnana Bharathi',        # Ullal / Bangalore University
    '560057': 'Ward 41 - Peenya Industrial Area', # Peenya / Dasarahalli
    '560058': 'Ward 41 - Peenya Industrial Area', # Peenya 2nd Stage
    '560059': 'Ward 159 - Kengeri',               # Kengeri Satellite Town
    '560060': 'Ward 198 - Hemmigepura',           # Kengeri
    '560072': 'Ward 128 - Nagarabhavi',           # Nagarabhavi / Chandra Layout
    '560073': 'Ward 40 - Dodda Bidarakallu',      # Nagasandra
    '560079': 'Ward 100 - Basaveshwara Nagar',    # Basaveshwara Nagar
    '560086': 'Ward 68 - Mahalakshmipuram',       # Mahalakshmi Layout
    '560091': 'Ward 129 - Jnana Bharathi',        # Visvesvaraya Layout
    '560096': 'Ward 43 - Nandini Layout',         # Nandini Layout

    # --- NEW / OUTER ZONES ---
    '560034': 'Ward 151 - Koramangala',           # Koramangala
    '560035': 'Ward 149 - Varthur',               # Sarjapur Road / Carmelaram
    '560063': 'Ward 4 - Yelahanka Satellite Town',# Yelahanka Air Force
    '560077': 'Ward 51 - Vijnanapura',            # Kothanur
    '560083': 'Ward 192 - Begur',                 # Bannerghatta Road / Kalkere
    '560087': 'Ward 149 - Varthur',               # Varthur / Gunjur
    '560095': 'Ward 151 - Koramangala',           # Koramangala 6th Block
    '560099': 'Ward 175 - Bommanahalli',          # Bommanahalli
    '560100': 'Ward 191 - Singasandra',           # Electronic City Phase 1
    '560102': 'Ward 174 - HSR Layout',            # HSR Layout
    '560103': 'Ward 150 - Bellandur',             # Bellandur / Green Glen Layout
    '560104': 'Ward 4 - Yelahanka Satellite Town',# Devanahalli (Approx)
}
LOCALITY_TO_WARD = {

# ===== WEST BENGALURU =====
"malleshwaram": "Ward 45 - Malleshwaram",
"malleswaram": "Ward 45 - Malleshwaram",
"rajajinagar": "Ward 99 - Rajaji Nagar",
"rajaji nagar": "Ward 99 - Rajaji Nagar",
"basaveshwaranagar": "Ward 100 - Basaveshwara Nagar",
"basaveshwara nagar": "Ward 100 - Basaveshwara Nagar",
"mahalakshmipuram": "Ward 68 - Mahalakshmi Layout",
"yeshwanthpur": "Ward 37 - Yeshwanthpur",
"yashwanthpur": "Ward 37 - Yeshwanthpur",
"peenya": "Ward 41 - Peenya Industrial Area",
"nagarbhavi": "Ward 71 - Nagarabhavi",
"vijayanagar": "Ward 48 - Chamarajpet",
"chamarajpet": "Ward 48 - Chamarajpet",
"magadi road": "Ward 71 - Nagarabhavi",

# ===== SOUTH BENGALURU =====
"jayanagar": "Ward 153 - Jayanagar",
"basavanagudi": "Ward 154 - Basavanagudi",
"banashankari": "Ward 161 - Banashankari",
"bsk": "Ward 161 - Banashankari",
"padmanabhanagar": "Ward 183 - Padmanabhanagar",
"jp nagar": "Ward 179 - JP Nagar",
"j p nagar": "Ward 179 - JP Nagar",
"btm": "Ward 176 - BTM Layout",
"btm layout": "Ward 176 - BTM Layout",
"hsr": "Ward 174 - HSR Layout",
"hsr layout": "Ward 174 - HSR Layout",
"arekere": "Ward 186 - Arekere",
"bommanahalli": "Ward 191 - Bommanahalli",
"electronic city": "Ward 198 - Electronic City",

# ===== CENTRAL BENGALURU =====
"majestic": "Ward 109 - Chickpete",
"chickpete": "Ward 109 - Chickpete",
"gandhinagar": "Ward 96 - Gandhinagar",
"yelahanka gandhinagar": "Ward 4 - Yelahanka Satellite Town",
"shanthinagar": "Ward 111 - Shanthinagar",
"sampangiram nagar": "Ward 110 - Sampangiram Nagar",
"richmond town": "Ward 111 - Shanthinagar",
"langford town": "Ward 111 - Shanthinagar",

# ===== EAST BENGALURU =====
"indiranagar": "Ward 80 - Hoysala Nagar",
"domlur": "Ward 80 - Hoysala Nagar",
"old airport road": "Ward 80 - Hoysala Nagar",
"ulsoor": "Ward 78 - Ulsoor",
"halasuru": "Ward 78 - Ulsoor",
"kr puram": "Ward 54 - KR Puram",
"krishnarajapuram": "Ward 54 - KR Puram",
"whitefield": "Ward 84 - Hagadur",
"hoodi": "Ward 84 - Hagadur",
"marathahalli": "Ward 85 - Doddanekkundi",
"kundalahalli": "Ward 85 - Doddanekkundi",
"mahadevapura": "Ward 82 - Mahadevapura",
"cv raman nagar": "Ward 82 - Mahadevapura",

# ===== NORTH BENGALURU =====
"hebbal": "Ward 21 - Hebbal",
"sahakarnagar": "Ward 20 - Sahakarnagar",
"rt nagar": "Ward 19 - RT Nagar",
"yelahanka": "Ward 4 - Yelahanka Satellite Town",
"yelahanka new town": "Ward 4 - Yelahanka Satellite Town",
"nagawara": "Ward 23 - Nagawara",
"thanisandra": "Ward 6 - Thanisandra",

# ===== NORTH WEST =====
"mathikere": "Ward 36 - Mathikere",
"sanjaynagar": "Ward 20 - Sahakarnagar",
"new bel road": "Ward 36 - Mathikere",
}
# --- 2. DYNAMICALLY GENERATE CHOICES ---
# Creates a sorted, unique list of wards for the dropdown menu
WARD_LIST_VALUES = sorted(list(set(PINCODE_TO_WARD.values())))
GENERATED_WARD_CHOICES = [('N/A', 'Not Assigned')] + [(ward, ward) for ward in WARD_LIST_VALUES]
def learn_pincode_and_ward(location, pincode):
    """
    Extracts Ward from the address and permanently learns new pincode → ward mapping.
    """
    import re
    global PINCODE_TO_WARD

    # Look for: "Ward 109 - Chickpete"
    match = re.search(r'(Ward\s+\d+\s*-\s*[A-Za-z ]+)', location)

    if not match:
        return None

    ward = match.group(1).strip()
    PINCODE_TO_WARD[pincode] = ward

    print(f"🧠 Learned new pincode: {pincode} → {ward}")
    return ward

# --- 3. TICKET MODEL ---
class Ticket(models.Model):
    STATUS_CHOICES = [
        ('New', 'New'),
        ('In Progress', 'In Progress'),
        ('Resolved', 'Resolved'),
    ]
    PRIORITY_CHOICES = [
        ('High', 'High'),
        ('Medium', 'Medium'),
        ('Low', 'Low'),
    ]

    problem = models.CharField(max_length=200)
    location = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    date_reported = models.DateTimeField(default=timezone.now)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='Medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='New')

    # Dynamically generated choices
    ward = models.CharField(
        max_length=100,
        choices=GENERATED_WARD_CHOICES,
        default='N/A',
        blank=True,
        null=True
    )

    assigned_engineer = models.ForeignKey(
        User,
        related_name='assigned_tickets',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    department = models.CharField(max_length=50, blank=True, null=True)
    reported_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    photo = models.ImageField(upload_to='ticket_photos/', blank=True, null=True)

    votes_count = models.IntegerField(default=0)
    upvoted_by = models.ManyToManyField(User, related_name='upvoted_tickets', blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        """
        Custom Save Logic:
        1. Auto-Detects Ward based on Pincode in the address.
        2. Auto-Assigns Department based on Problem Type.
        """
        # 1. AUTO-DETECT WARD from Location (PINCODE → Locality fallback)
        if (not self.ward or self.ward == 'N/A') and self.location:

            address = self.location.lower()
            ward_found = False

            # 🔹 1) First try PINCODE (most reliable)
            pincode_match = re.search(r'560\d{3}', self.location)
            print("Detected pincode:", pincode_match.group() if pincode_match else "NONE")

            if pincode_match:
                pincode = pincode_match.group()
                if pincode in PINCODE_TO_WARD:
                    self.ward = PINCODE_TO_WARD[pincode]
                    ward_found = True
                    print(f"Pincode match: {pincode} → {self.ward}")
                else:
                    learned = learn_pincode_and_ward(self.location, pincode)
                    if learned:
                        self.ward = learned
                        ward_found = True

            # 🔹 2) If pincode failed, try LOCALITY
            if not ward_found:
                for area, ward_name in sorted(LOCALITY_TO_WARD.items(), key=lambda x: -len(x[0])):
                    if area in address:
                        self.ward = ward_name
                        ward_found = True
                        print(f"Locality fallback: {area} → {ward_name}")
                        break

        # 2. AUTO-ASSIGN DEPARTMENT
        if not self.department:
            if self.problem in ['Pothole', 'Streetlight', 'Broken Footpath']:
                self.department = 'Engineering Department'
            elif self.problem in ['Garbage', 'Dead Animal']:
                self.department = 'Solid Waste Management (SWM)'
            elif self.problem in ['Drainage', 'Mosquitoes']:
                self.department = 'Health Department'

        super().save(*args, **kwargs)

        # 3. AUTO-ASSIGN ENGINEER
        if self.ward and self.ward != 'N/A':
            ward_number = self.ward.split(' ')[1]
            username = f"ward{ward_number}"

            engineer, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": "Engineer",
                    "last_name": ward_number
                }
            )

            if created:
                engineer.set_password("password123")
                engineer.is_staff = True
                engineer.save()
                engineer.profile.ward = self.ward
                engineer.profile.save()
                print(f"👷 Auto-created Engineer for {self.ward}")

            self.assigned_engineer = engineer
            super().save(update_fields=["assigned_engineer"])
    def __str__(self):
        return f"#{self.id} - {self.problem} ({self.ward})"


# --- 4. PROFILE MODEL ---
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    mobile_number = models.CharField(max_length=15)

    # Use the same Generated List for consistency
    ward = models.CharField(
        max_length=100,
        choices=GENERATED_WARD_CHOICES,
        default='N/A',
        blank=True
    )

    def __str__(self):
        return f"{self.user.username}'s Profile - {self.ward}"