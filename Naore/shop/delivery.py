# PLACEHOLDER fees (naira) and timelines: replace with your real courier rates.
STATES = ("Abia Adamawa Akwa-Ibom Anambra Bauchi Bayelsa Benue Borno Cross-River Delta Ebonyi Edo Ekiti Enugu "
          "FCT-Abuja Gombe Imo Jigawa Kaduna Kano Katsina Kebbi Kogi Kwara Lagos Nasarawa Niger Ogun Ondo Osun "
          "Oyo Plateau Rivers Sokoto Taraba Yobe Zamfara").split()
SOUTH_WEST = {"Ekiti", "Ogun", "Ondo", "Osun", "Oyo"}

def rate(state):
    if state == "Lagos":
        return 2500, "1-2 business days"
    if state in SOUTH_WEST:
        return 3500, "2-3 business days"
    return 5000, "3-5 business days"
