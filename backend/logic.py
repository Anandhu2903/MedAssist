def check_drug_effectiveness(drug_name: str):
    drug_name = drug_name.lower()
 
    # Simple mock rules (we will improve later)
    if drug_name == "cetuximab":
        return {
            "effective": True,
            "risk": "Low",
            "explanation": "No pathogenic KRAS mutation detected"
        }
 
    elif drug_name == "warfarin":
        return {
            "effective": True,
            "risk": "Medium",
            "explanation": "Dosage adjustment may be required based on genetics"
        }
 
    else:
        return {
            "effective": False,
            "risk": "Unknown",
            "explanation": "Drug not found in knowledge base"
        }     
     