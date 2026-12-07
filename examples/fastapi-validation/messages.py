"""User-facing response messages in the supported languages, chosen by Accept-Language or ``?lang=``."""

DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = ("en", "de", "fr", "it", "nl", "cs", "sk")

# message key -> language -> text (str.format placeholders in braces). English is the fallback.
MESSAGES: dict[str, dict[str, str]] = {
    "address_valid": {
        "en": "Address validated successfully",
        "de": "Adresse erfolgreich validiert",
        "fr": "Adresse validée avec succès",
        "it": "Indirizzo convalidato con successo",
        "nl": "Adres succesvol gevalideerd",
        "cs": "Adresa byla úspěšně ověřena",
        "sk": "Adresa bola úspešne overená",
    },
    "address_invalid": {
        "en": "Address could not be validated",
        "de": "Die Adresse konnte nicht validiert werden",
        "fr": "L'adresse n'a pas pu être validée",
        "it": "Impossibile convalidare l'indirizzo",
        "nl": "Het adres kon niet worden gevalideerd",
        "cs": "Adresu se nepodařilo ověřit",
        "sk": "Adresu sa nepodarilo overiť",
    },
    "address_invalid_reason": {
        "en": "Address could not be validated: {reason}",
        "de": "Die Adresse konnte nicht validiert werden: {reason}",
        "fr": "L'adresse n'a pas pu être validée : {reason}",
        "it": "Impossibile convalidare l'indirizzo: {reason}",
        "nl": "Het adres kon niet worden gevalideerd: {reason}",
        "cs": "Adresu se nepodařilo ověřit: {reason}",
        "sk": "Adresu sa nepodarilo overiť: {reason}",
    },
    "validation_failed": {
        "en": "Address validation failed: {error}",
        "de": "Adressvalidierung fehlgeschlagen: {error}",
        "fr": "Échec de la validation de l'adresse : {error}",
        "it": "Convalida dell'indirizzo non riuscita: {error}",
        "nl": "Adresvalidatie mislukt: {error}",
        "cs": "Ověření adresy selhalo: {error}",
        "sk": "Overenie adresy zlyhalo: {error}",
    },
    "api_key_missing": {
        "en": "API key not configured",
        "de": "API-Schlüssel nicht konfiguriert",
        "fr": "Clé API non configurée",
        "it": "Chiave API non configurata",
        "nl": "API-sleutel niet geconfigureerd",
        "cs": "API klíč není nakonfigurován",
        "sk": "API kľúč nie je nakonfigurovaný",
    },
    "client_init_failed": {
        "en": "Failed to initialize API client: {error}",
        "de": "API-Client konnte nicht initialisiert werden: {error}",
        "fr": "Impossible d'initialiser le client API : {error}",
        "it": "Impossibile inizializzare il client API: {error}",
        "nl": "API-client kon niet worden geïnitialiseerd: {error}",
        "cs": "Nepodařilo se inicializovat klienta API: {error}",
        "sk": "Nepodarilo sa inicializovať klienta API: {error}",
    },
    "autocomplete_failed": {
        "en": "Autocomplete failed: {error}",
        "de": "Autovervollständigung fehlgeschlagen: {error}",
        "fr": "Échec de l'autocomplétion : {error}",
        "it": "Completamento automatico non riuscito: {error}",
        "nl": "Automatisch aanvullen mislukt: {error}",
        "cs": "Automatické doplňování selhalo: {error}",
        "sk": "Automatické dopĺňanie zlyhalo: {error}",
    },
    "user_not_found": {
        "en": "User {user_id} not found",
        "de": "Benutzer {user_id} nicht gefunden",
        "fr": "Utilisateur {user_id} introuvable",
        "it": "Utente {user_id} non trovato",
        "nl": "Gebruiker {user_id} niet gevonden",
        "cs": "Uživatel {user_id} nebyl nalezen",
        "sk": "Používateľ {user_id} nebol nájdený",
    },
}


def _supported(tag: str) -> str | None:
    """Map a language tag such as ``de-CH`` to a supported language code, or None."""
    primary = tag.strip().lower().replace("_", "-").split("-")[0]
    return primary if primary in SUPPORTED_LANGUAGES else None


def negotiate_language(accept_language: str | None = None, override: str | None = None) -> str:
    """Pick the response language: ``override`` (``?lang=``) first, then Accept-Language q-values, then English."""
    if override and (lang := _supported(override)):
        return lang
    candidates: list[tuple[float, int, str]] = []
    for position, part in enumerate((accept_language or "").split(",")):
        tag, *params = part.split(";")
        quality = 1.0
        for param in params:
            name, _, value = param.partition("=")
            if name.strip() == "q":
                try:
                    quality = float(value)
                except ValueError:
                    quality = 0.0
        if quality > 0 and (lang := _supported(tag)):
            candidates.append((-quality, position, lang))
    return min(candidates)[2] if candidates else DEFAULT_LANGUAGE


def translate(key: str, lang: str = DEFAULT_LANGUAGE, **params: object) -> str:
    """Return message ``key`` in ``lang`` (English if missing), with ``params`` substituted."""
    texts = MESSAGES[key]
    return texts.get(lang, texts[DEFAULT_LANGUAGE]).format(**params)
