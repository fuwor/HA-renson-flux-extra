# Extra meetwaarden voor Renson Flux

Versie 1.1.2 toont ook de veldnamen en gegevenstypen van het volledige antwoord.

Deze experimentele uitbreiding gebruikt de bestaande lokale Renson Flux-integratie. Ze leest de antwoorden van de bestaande routes sensors, ventilation en global. Er worden geen nieuwe bedieningsopdrachten verstuurd.

## Installatie

1. Maak een back-up van je huidige map custom_components/renson_flux.
2. Vervang die map in de Home Assistant-configuratiemap door de gelijknamige map uit deze ZIP.
3. Herstart Home Assistant. De bestaande integratieconfiguratie blijft behouden.
4. Zoek onder Instellingen → Apparaten & diensten → Entiteiten naar Renson. Herkende numerieke velden verschijnen als extra sensoren.

## Veldnamen bekijken

Zoek in de entiteitenlijst ook naar Renson measurement paths. Deze diagnose-entiteit is standaard uitgeschakeld. Schakel haar in en bekijk na het bijwerken de attributen in Ontwikkelaarstools → Toestanden.

- response_paths toont veldnamen en gegevenstypen van het volledige antwoord, tot de ingestelde limiet.
- endpoint_status toont de uitkomst per gegevensgroep.
- field_paths toont beschikbare veldnamen, zonder tekstwaarden.
- numeric_fields toont numerieke velden met hun waarden.
- fields_truncated geeft aan of de lijst is afgekapt.

De diagnose laat bekende identificatie- en configuratievelden weg. Controleer de inhoud voordat je die deelt.

## Beperkingen

De herkenning gebruikt veldnamen. De precieze API-respons van de Flux GO Wall Compact 350 is onbekend. Als de API alleen kwalitatieve niveaus teruggeeft of de velden anders noemt, verschijnen de gewenste sensoren nog niet. De Installer-app kan meer gegevens tonen dan de lokale API beschikbaar stelt.

Voor herkenbare temperatuur-, debiet-, CO2- en relatieve-vochtigheidsvelden worden respectievelijk °C, m³/h, ppm en % aangenomen. Controleer waarden en eenheden aan de hand van de Installer-app. Voor VOC wordt geen eenheid aangenomen. De gegevens worden iedere 15 minuten bijgewerkt.

Deze versie is met voorbeelddata getest en nog niet op een echte Home Assistant-installatie of jouw toestel. Als meetwaarden ontbreken, deel dan de relevante veldnamen en waarden uit de diagnose, zonder API-sleutel of identificerende gegevens.
