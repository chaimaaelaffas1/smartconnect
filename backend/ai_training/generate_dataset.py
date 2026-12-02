"""
Génère un jeu de données SYNTHÉTIQUE de réclamations télécom en français.

⚠ Ces textes sont fabriqués par gabarits : ils ne représentent PAS de vrais clients.
Le score obtenu sur ces données est donc optimiste (voir le jeu écrit à la main).

Usage (depuis backend, venv activé) :
    python -m ai_training.generate_dataset
    python -m ai_training.generate_dataset --per-class 300 --seed 42
"""

import argparse
import csv
import random
import unicodedata
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"

LABELS = [
    "billing",
    "mobile_network",
    "internet_fiber",
    "plan_offer",
    "sim_activation",
    "customer_service",
    "other",
]

# Courts titres (le sujet d'un ticket) : UN par scénario (voir GROUPS_PER_CLASS)
TITLES: dict[str, list[str]] = {
    "billing": [
        "Problème de facture",
        "Facture incorrecte",
        "Montant inhabituel sur ma facture",
        "Remboursement demandé",
        "Prélèvement inconnu",
        "Erreur de facturation",
        "Paiement non enregistré",
    ],
    "mobile_network": [
        "Problème de réseau",
        "Pas de signal",
        "Appels coupés",
        "Réseau mobile instable",
        "Internet mobile lent",
        "SMS non reçus",
        "Mauvaise couverture",
    ],
    "internet_fiber": [
        "Fibre en panne",
        "Problème de connexion internet",
        "Wifi instable",
        "Box en panne",
        "Débit trop faible",
        "Demande d'intervention technicien",
        "Installation fibre",
    ],
    "plan_offer": [
        "Changement de forfait",
        "Question sur les offres",
        "Résiliation d'abonnement",
        "Promotion non appliquée",
        "Ajout d'une option",
        "Forfait non adapté",
        "Demande de migration d'offre",
    ],
    "sim_activation": [
        "Carte SIM non activée",
        "Code PUK demandé",
        "Remplacement de SIM",
        "Portabilité de mon numéro",
        "SIM bloquée",
        "Activation de ligne",
        "Passage à l'eSIM",
    ],
    "customer_service": [
        "Plainte contre un agent",
        "Service client injoignable",
        "Réclamation sans réponse",
        "Mauvais accueil",
        "Rappel non effectué",
        "Insatisfaction sur le suivi",
        "Attente trop longue",
    ],
    "other": [
        "Question générale",
        "Information sur mon compte",
        "Suggestion",
        "Demande d'attestation",
        "Bug dans l'application",
        "Question diverse",
        "Félicitations",
    ],
}

# Fragments de plaintes (commencent par une minuscule : ils sont insérés dans une phrase)
FRAGMENTS: dict[str, list[str]] = {
    "billing": [
        "ma facture est beaucoup trop élevée",
        "j'ai été facturé deux fois pour le même mois",
        "il y a des frais que je ne comprends pas sur ma facture",
        "le montant prélevé ne correspond pas à mon forfait",
        "je n'ai pas reçu ma facture ce mois-ci",
        "je demande le remboursement d'un prélèvement en trop",
        "on m'a débité un montant que je ne reconnais pas",
        "la TVA appliquée sur ma facture me semble incorrecte",
        "ma recharge n'a pas été prise en compte et mon solde est resté à zéro",
        "j'ai payé ma facture mais elle apparaît toujours impayée",
        "je conteste le tarif appliqué à mes appels",
        "le détail de ma facture ne correspond pas à ma consommation",
        "mon paiement a été débité mais n'est pas enregistré",
        "je voudrais un échéancier de paiement pour ma facture",
    ],
    "mobile_network": [
        "je n'ai plus de réseau sur mon téléphone",
        "mes appels se coupent au bout de quelques minutes",
        "la 4G ne fonctionne plus dans mon quartier",
        "je ne reçois plus aucun SMS",
        "le signal est très faible chez moi",
        "impossible de passer des appels, j'entends une tonalité d'erreur",
        "mon internet mobile est extrêmement lent",
        "la couverture réseau est mauvaise dans mon immeuble",
        "la qualité des appels est mauvaise, la voix est hachée",
        "je n'arrive plus à envoyer de messages",
        "le réseau tombe plusieurs fois par jour",
        "il n'y a pas de 5G alors que ma zone est annoncée couverte",
        "mon téléphone affiche appels d'urgence uniquement",
        "il semble y avoir une antenne en panne près de chez moi",
    ],
    "internet_fiber": [
        "ma connexion fibre est coupée",
        "la box affiche un voyant rouge",
        "le wifi se déconnecte plusieurs fois par jour",
        "le débit de ma connexion internet est très inférieur à mon offre",
        "je n'ai plus internet à la maison",
        "le routeur redémarre tout seul",
        "je souhaite planifier l'intervention d'un technicien pour l'installation de la fibre",
        "mon modem ne se connecte plus",
        "la latence est énorme, impossible de jouer en ligne",
        "le technicien n'est pas venu au rendez-vous prévu",
        "le signal wifi est très faible dans les chambres",
        "ma ligne ADSL est instable",
        "la fibre n'est toujours pas raccordée dans mon immeuble",
        "la box ne s'allume plus",
    ],
    "plan_offer": [
        "je souhaite changer de forfait pour avoir plus de data",
        "je voudrais résilier mon abonnement à la fin du mois",
        "la promotion annoncée n'a pas été appliquée sur ma ligne",
        "quelles sont les offres disponibles pour un étudiant",
        "je veux activer une option appels internationaux",
        "j'aimerais passer à un forfait moins cher",
        "on m'a promis une offre que je ne vois pas sur mon compte",
        "je veux migrer vers une offre sans engagement",
        "je souhaite ajouter une option data supplémentaire",
        "comment bénéficier de l'offre famille",
        "je voudrais comprendre la différence entre deux forfaits",
        "mon forfait a changé sans que j'aie donné mon accord",
        "je veux suspendre temporairement mon abonnement",
        "je voudrais conserver mon forfait en changeant de téléphone",
    ],
    "sim_activation": [
        "ma nouvelle carte SIM ne s'active pas",
        "ma carte SIM est bloquée et demande un code PUK",
        "j'ai perdu ma carte SIM et je veux la remplacer en gardant mon numéro",
        "je souhaite conserver mon numéro en changeant d'opérateur",
        "mon téléphone affiche SIM non valide",
        "j'ai oublié mon code PIN et la carte est verrouillée",
        "je veux passer à l'eSIM",
        "ma ligne n'est toujours pas activée après mon achat",
        "on m'a volé mon téléphone, je veux bloquer ma SIM",
        "la carte SIM n'est pas reconnue par mon téléphone",
        "je n'arrive pas à activer ma ligne avec le code reçu",
        "je veux transférer mon numéro vers une nouvelle SIM",
        "le numéro attribué à ma ligne ne fonctionne pas",
        "ma SIM a été désactivée sans raison",
    ],
    "customer_service": [
        "le conseiller en boutique a été impoli avec moi",
        "personne ne répond à mes messages depuis une semaine",
        "j'ai contacté le service client trois fois sans solution",
        "on m'a promis un rappel qui n'a jamais eu lieu",
        "l'attente en boutique était beaucoup trop longue",
        "je suis très insatisfait de la prise en charge de ma demande précédente",
        "l'agent m'a donné des informations contradictoires",
        "ma réclamation précédente est restée sans réponse",
        "l'accueil téléphonique est désagréable",
        "je demande à parler à un responsable",
        "mon dossier a été transféré plusieurs fois sans que personne ne le traite",
        "le personnel de l'agence ne connaissait pas la procédure",
        "je déplore le manque de suivi de mon dossier",
        "le délai de traitement de ma demande est inadmissible",
    ],
    "other": [
        "je voudrais mettre à jour mes informations personnelles sur mon compte",
        "je souhaite proposer une amélioration pour l'application",
        "comment modifier l'adresse e-mail de mon compte",
        "je voudrais une attestation d'abonnement",
        "l'application affiche une erreur à l'ouverture",
        "je cherche les horaires d'ouverture de vos agences",
        "avez-vous une agence près de chez moi",
        "je voudrais savoir comment fonctionne le programme de fidélité",
        "j'ai une question générale sur la protection de mes données",
        "merci pour votre service, je voulais simplement vous féliciter",
        "je souhaite obtenir un justificatif pour mon employeur",
        "comment supprimer mon compte",
        "pouvez-vous m'envoyer la documentation de vos services",
        "je voudrais signaler une erreur dans mon nom sur le contrat",
    ],
}

# Chaque catégorie compte 14 fragments = 7 SCÉNARIOS de 2 fragments voisins (indices 2k et 2k+1).
# Un exemple n'utilise que les fragments d'UN scénario et le titre de CE scénario ; le scénario
# sert d'identifiant de groupe pour le découpage entraînement / test (voir train_classifier.py).
GROUPS_PER_CLASS = 7
assert all(len(FRAGMENTS[label]) == 2 * GROUPS_PER_CLASS for label in LABELS)
assert all(len(TITLES[label]) == GROUPS_PER_CLASS for label in LABELS)

OPENERS = [
    "Bonjour,",
    "Bonsoir,",
    "Salam,",
    "Svp,",
    "Bonjour l'équipe,",
    "Madame, Monsieur,",
    "",
    "",
]

# Phrases de contexte : "incident" pour les pannes, "neutre" pour les demandes
CONTEXTS = {
    "incident": [
        "Cela dure depuis hier.",
        "Le problème est apparu ce matin.",
        "Cela dure depuis plusieurs jours.",
        "C'est la deuxième fois ce mois-ci.",
        "Le problème dure depuis ce week-end.",
        "",
    ],
    "neutre": [
        "Je suis client chez vous depuis plusieurs années.",
        "Je compte sur vous pour régler cela.",
        "C'est très gênant pour moi.",
        "Je l'ai remarqué hier.",
        "",
        "",
    ],
}
INCIDENT_LABELS = {
    "mobile_network",
    "internet_fiber",
    "sim_activation",
    "customer_service",
}

CLOSERS = [
    "Merci de votre aide.",
    "Merci d'avance.",
    "Pouvez-vous régler cela rapidement ?",
    "J'attends votre retour.",
    "Cordialement.",
    "Quelqu'un peut m'aider ?",
    "",
    "",
]

# Phrases qui évoquent UNE AUTRE catégorie : elles brouillent volontairement les pistes
DISTRACTORS: list[tuple[str, str]] = [
    ("plan_offer", "Je suis abonné au forfait Confort."),
    ("plan_offer", "J'ai changé de forfait le mois dernier."),
    ("billing", "Je règle toujours ma facture à temps."),
    ("billing", "Ma dernière facture était normale."),
    ("sim_activation", "J'ai pourtant la même carte SIM depuis deux ans."),
    ("internet_fiber", "J'ai aussi la fibre à la maison."),
    ("mobile_network", "Mon téléphone est un modèle récent."),
    ("mobile_network", "Je suis souvent en déplacement."),
    ("customer_service", "J'ai déjà appelé le service client."),
    ("customer_service", "Un conseiller m'avait répondu la dernière fois."),
    ("other", "J'utilise l'application tous les jours."),
]

SMS_REPLACEMENTS = {
    "problème": "pb",
    "s'il vous plaît": "svp",
    "téléphone": "tel",
    "beaucoup": "bcp",
    "merci": "mrc",
    "maintenant": "mtn",
}


def strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(char for char in decomposed if unicodedata.category(char) != "Mn")


def add_typo(text: str, rng: random.Random) -> str:
    """Inverse deux lettres voisines à l'intérieur d'un mot (ex. facture -> factrue)."""
    words = text.split(" ")
    candidates = [
        i for i, word in enumerate(words) if len(word) >= 5 and word.isalpha()
    ]
    if not candidates:
        return text
    index = rng.choice(candidates)
    word = words[index]
    position = rng.randint(1, len(word) - 3)
    words[index] = (
        word[:position] + word[position + 1] + word[position] + word[position + 2 :]
    )
    return " ".join(words)


def capitalize_first(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text


def build_sample(label: str, rng: random.Random) -> tuple[str, str]:
    """Fabrique UNE réclamation de la catégorie `label`. Retourne (texte, identifiant de scénario)."""
    scenario = rng.randrange(GROUPS_PER_CLASS)
    pair = FRAGMENTS[label][
        2 * scenario : 2 * scenario + 2
    ]  # les 2 fragments du scénario
    fragment = rng.choice(pair)
    sentences = [fragment]
    # Deuxième plainte du MÊME scénario dans 40 % des cas
    if rng.random() < 0.4:
        other_fragment = pair[1] if fragment == pair[0] else pair[0]
        sentences.append(
            rng.choice(["de plus, ", "et aussi ", "en plus, "]) + other_fragment
        )

    body = (
        " ".join(
            capitalize_first(s) + "." if i == 0 else s + "."
            for i, s in enumerate(sentences)
        )
        .replace(". de plus", ". De plus")
        .replace(". et aussi", ". Et aussi")
        .replace(". en plus", ". En plus")
    )

    opener = rng.choice(OPENERS)
    group = "incident" if label in INCIDENT_LABELS else "neutre"
    context = rng.choice(CONTEXTS[group])
    closer = rng.choice(CLOSERS)

    parts = [opener, body, context]
    # Phrase distractrice (autre catégorie) dans 30 % des cas
    if rng.random() < 0.30:
        distractor_label, distractor = rng.choice(DISTRACTORS)
        if distractor_label != label:
            parts.append(distractor)
    parts.append(closer)
    description = " ".join(part for part in parts if part).strip()

    # Dans 85 % des cas, le ticket a un sujet (comme dans l'application)
    text = (
        f"{TITLES[label][scenario]}. {description}"
        if rng.random() < 0.85
        else description
    )

    # --- Bruit réaliste ---
    if rng.random() < 0.10:
        for long_form, short_form in SMS_REPLACEMENTS.items():
            text = text.replace(long_form, short_form)
    if rng.random() < 0.15:
        text = add_typo(text, rng)
    if rng.random() < 0.15:
        text = strip_accents(text)
    if rng.random() < 0.25:
        text = text.lower()
    if rng.random() < 0.20:
        text = text.rstrip(".")
    return " ".join(
        text.split()
    ), f"{label}:{scenario}"  # texte normalisé, identifiant du scénario


def generate(per_class: int, seed: int) -> list[tuple[str, str, str]]:
    rng = random.Random(seed)
    rows: list[tuple[str, str, str]] = []
    seen: set[str] = set()
    for label in LABELS:
        count, attempts = 0, 0
        while count < per_class and attempts < per_class * 50:
            attempts += 1
            text, group = build_sample(label, rng)
            if (
                text in seen
            ):  # pas de doublon exact : sinon test et entraînement pourraient partager des lignes
                continue
            seen.add(text)
            rows.append((text, label, group))
            count += 1
    rng.shuffle(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Génère le jeu de données synthétique."
    )
    parser.add_argument(
        "--per-class",
        type=int,
        default=300,
        help="Exemples par catégorie (défaut : 300)",
    )
    parser.add_argument(
        "--seed", type=int, default=42, help="Graine aléatoire (défaut : 42)"
    )
    args = parser.parse_args()

    rows = generate(args.per_class, args.seed)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    output = DATA_DIR / "synthetic_dataset.csv"
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, quoting=csv.QUOTE_ALL)
        writer.writerow(["text", "label", "group"])
        writer.writerows(rows)

    print(f"{len(rows)} exemples écrits dans {output}")
    for label in LABELS:
        print(f"  - {label:17} {sum(1 for _, l, _ in rows if l == label)}")
    print(f"{len({group for _, _, group in rows})} scénarios (groupes) au total.")
    print("\nExemples :")
    for text, label, group in rows[:5]:
        print(f"  [{group}] {text}")


if __name__ == "__main__":
    main()
