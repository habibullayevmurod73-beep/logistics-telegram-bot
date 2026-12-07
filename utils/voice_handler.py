import speech_recognition as sr
import soundfile as sf
import os
import re

def convert_ogg_to_wav(ogg_path, wav_path):
    try:
        data, samplerate = sf.read(ogg_path)
        sf.write(wav_path, data, samplerate)
        return True
    except Exception as e:
        print(f"Conversion Error: {e}")
        return False

def recognize_audio(wav_path, lang='uz-UZ'):
    r = sr.Recognizer()
    with sr.AudioFile(wav_path) as source:
        audio = r.record(source)
    try:
        text = r.recognize_google(audio, language=lang)
        return text
    except sr.UnknownValueError:
        return None
    except sr.RequestError:
        return "ERROR_API"

def parse_command(text, companies, products):
    """
    Parses natural text to extract intent, Company, Product, Count, and Amount.
    text: Recognized string
    companies: List of company names
    products: List of product names
    Returns: dict with 'type', 'company', 'product', 'count', 'amount'
    """
    text = text.lower()
    result = {
        'type': 'shipment', # default
        'company': None,
        'product': None,
        'count': None, 
        'amount': None
    }
    
    # 0. Check Intent
    payment_keywords = ["to'lov", "tolov", "pul", "o'tkazdi", "tushdi", "berdi"]
    if any(kw in text for kw in payment_keywords):
        result['type'] = 'payment'
        
    # 1. Extract Numbers (Count or Amount)
    # Remove spaces in numbers (e.g. 100 000)
    clean_text = re.sub(r'(\d)\s+(\d)', r'\1\2', text)
    numbers = re.findall(r'\d+[.,]?\d*', clean_text)
    
    val = 0
    if numbers:
        try:
            val = float(numbers[0].replace(',', '.'))
        except: pass
        
    if result['type'] == 'payment':
        result['amount'] = val
    else:
        result['count'] = val
            
    # 2. Extract Company
    sorted_companies = sorted(companies, key=len, reverse=True)
    for comp in sorted_companies:
        if comp.lower() in text:
            result['company'] = comp
            break
            
    # 3. Extract Product (only if shipment)
    if result['type'] == 'shipment':
        sorted_products = sorted(products, key=len, reverse=True)
        for prod in sorted_products:
            # Check basic match
            if prod.lower() in text:
                result['product'] = prod
                break
            # Check heuristic (e.g. "gipsokartondan")
            if len(prod) > 4 and prod.lower()[:-1] in text: # simple stemming check
                 result['product'] = prod
                 break
            
    return result
