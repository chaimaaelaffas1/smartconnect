"""
Écrit les 20 documents de départ de la base de connaissances dans backend/knowledge_base/.

⚠ Contenu FICTIF : SmartConnect est un opérateur imaginaire (projet de démonstration).
Tarifs, délais et procédures sont inventés et cohérents avec les données de démonstration.

Usage (depuis backend, venv activé) :
    python -m ai_training.write_knowledge_base
"""

from pathlib import Path

KB_DIR = Path(__file__).resolve().parents[1] / "knowledge_base"

DOCUMENTS: list[tuple[str, str, str]] = [
    (
        "activer-carte-sim",
        "Activer une carte SIM",
        """Une carte SIM SmartConnect est activée automatiquement dans les 2 heures qui suivent l'achat de la ligne.

Pour vérifier l'activation : insérez la carte, redémarrez le téléphone puis attendez quelques minutes que le réseau apparaisse.

Si la carte n'est toujours pas activée après 2 heures, essayez-la dans un autre téléphone pour écarter un problème d'appareil. Si le problème persiste, déposez une réclamation dans la catégorie « SIM / Activation » en indiquant le numéro de la ligne et la date d'achat.

Ne communiquez jamais votre code PIN ou PUK à un tiers.""",
    ),
    (
        "sim-perdue-volee",
        "SIM perdue ou volée",
        """En cas de perte ou de vol, demandez le blocage immédiat de la ligne pour éviter toute utilisation frauduleuse : déposez une réclamation dans la catégorie « SIM / Activation » en précisant « SIM volée » ou « SIM perdue ».

Le numéro de téléphone est conservé : une nouvelle carte SIM est émise pour la même ligne. Le remplacement est gratuit en cas de vol sur présentation du dépôt de plainte, et facturé 20 MAD en cas de perte simple (tarif fictif).

La nouvelle carte est activée dans un délai de 24 heures ouvrées après la vérification de votre identité.""",
    ),
    (
        "code-pin-puk",
        "Code PIN bloqué et code PUK",
        """Après 3 saisies erronées du code PIN, la carte SIM est verrouillée et demande le code PUK.

Le code PUK figure sur la carte plastique d'origine dans laquelle votre SIM était découpée. Après 10 saisies erronées du PUK, la carte est définitivement bloquée et doit être remplacée.

Si vous avez perdu votre code PUK, déposez une réclamation « SIM / Activation » : l'équipe vous guide après vérification de votre identité. Ne donnez jamais votre PUK par message ou par téléphone à une personne qui vous contacte spontanément.""",
    ),
    (
        "portabilite-numero",
        "Conserver son numéro en changeant d'opérateur",
        """Vous pouvez conserver votre numéro en arrivant chez SmartConnect depuis un autre opérateur, ou l'inverse.

Pour demander la portabilité, déposez une réclamation dans la catégorie « SIM / Activation » en indiquant votre numéro actuel, le nom de votre opérateur actuel et le numéro de votre pièce d'identité.

Le délai indicatif est de 3 jours ouvrés (information fictive). Pendant ce délai, ne résiliez pas votre ancienne ligne : la résiliation est effectuée automatiquement lors du transfert. Votre ligne peut être brièvement indisponible le jour du transfert.""",
    ),
    (
        "forfaits-disponibles",
        "Les forfaits SmartConnect",
        """SmartConnect propose cinq forfaits mensuels (offres et tarifs fictifs) :

- SmartConnect Start : 49 MAD par mois, 2 Go de data, 60 minutes d'appels, 50 SMS.
- SmartConnect Essentiel : 99 MAD par mois, 10 Go de data, 200 minutes d'appels, 100 SMS.
- SmartConnect Confort : 149 MAD par mois, 25 Go de data, 400 minutes d'appels, 200 SMS.
- SmartConnect Premium : 249 MAD par mois, 60 Go de data, 1 000 minutes d'appels, 500 SMS.
- SmartConnect Illimité Pro : 399 MAD par mois, 150 Go de data, 3 000 minutes d'appels, 1 000 SMS.

Vous pouvez consulter ces offres dans la page « Forfaits » de votre espace client. Au-delà du volume de data inclus, chaque Go supplémentaire est facturé 10 MAD.""",
    ),
    (
        "changer-de-forfait",
        "Changer de forfait",
        """Pour changer de forfait, déposez une réclamation dans la catégorie « Forfait / Offre » en indiquant le forfait souhaité (voir la page « Forfaits »).

Le changement est appliqué à partir du début du mois suivant la demande, afin de ne pas modifier la facture du mois en cours. Vous pouvez passer à un forfait supérieur ou inférieur ; il n'y a pas de frais de changement (information fictive).

Avant de choisir, comparez votre consommation réelle sur la page « Consommation » : si vous dépassez régulièrement votre data incluse, un forfait supérieur est souvent plus économique que les Go supplémentaires.""",
    ),
    (
        "resilier-abonnement",
        "Résilier son abonnement",
        """Pour résilier un abonnement, déposez une réclamation dans la catégorie « Forfait / Offre » avec la mention « Résiliation » et le numéro de la ligne concernée.

La résiliation prend effet à la fin du mois en cours, avec un préavis de 10 jours (information fictive). La dernière facture est émise le mois suivant et couvre la consommation jusqu'à la date de fin. Les forfaits sans engagement n'entraînent aucune pénalité.

Pensez à demander la portabilité si vous souhaitez conserver votre numéro chez un autre opérateur : la résiliation est alors réalisée automatiquement.""",
    ),
    (
        "consulter-consommation",
        "Consulter sa consommation",
        """La page « Consommation » de votre espace client affiche, pour chaque ligne, la data, les minutes d'appels et les SMS consommés ce mois-ci par rapport à ce que comprend votre forfait. Une barre passe à l'orange à 80 % puis au rouge au-delà de 100 %.

Un graphique montre l'historique des 6 derniers mois : choisissez la ligne et la mesure (data, appels ou SMS).

Dans cette version de démonstration, les données de consommation sont simulées.""",
    ),
    (
        "depassement-data",
        "Dépassement de forfait data",
        """Si vous consommez plus de data que ce que comprend votre forfait, chaque Go supplémentaire est facturé 10 MAD sur votre prochaine facture. Votre connexion n'est pas coupée.

Pour éviter les surprises : surveillez la page « Consommation », désactivez les mises à jour automatiques des applications en réseau mobile, utilisez le wifi quand c'est possible, ou passez à un forfait comprenant plus de data.

Si vous contestez un dépassement, déposez une réclamation « Facturation » en indiquant le mois concerné.""",
    ),
    (
        "comprendre-facture",
        "Comprendre sa facture",
        """Votre facture est émise le premier jour du mois suivant la période facturée. Elle comprend le prix de votre forfait et, le cas échéant, les Go de data consommés au-delà du forfait (10 MAD par Go).

Chaque facture porte un numéro (INV-année-numéro), la période, le montant en dirhams, la date d'échéance et un statut :
- En attente : la facture n'est pas encore réglée et son échéance n'est pas dépassée.
- Payée : le règlement a été enregistré.
- En retard : l'échéance est dépassée sans règlement.

Retrouvez toutes vos factures dans la page « Factures » de l'espace client.""",
    ),
    (
        "payer-facture",
        "Payer sa facture",
        """Une facture doit être réglée dans les 15 jours qui suivent son émission. Passé ce délai, elle passe au statut « En retard ».

Dans cette version de démonstration de SmartConnect, le paiement en ligne n'est pas disponible : les statuts des factures sont gérés par l'administrateur à titre d'illustration et aucun véritable paiement n'est effectué.

Pour toute question sur un règlement, un retard ou un échéancier, déposez une réclamation dans la catégorie « Facturation ».""",
    ),
    (
        "facture-elevee",
        "Facture plus élevée que d'habitude",
        """Une facture plus élevée que d'habitude s'explique le plus souvent par un dépassement de data (10 MAD par Go supplémentaire), un changement de forfait en cours de mois ou une période de facturation différente.

Vérifiez d'abord la page « Consommation » pour le mois concerné, puis comparez avec le forfait indiqué dans la page « Forfaits ».

Si le montant ne s'explique pas, déposez une réclamation « Facturation » avec le numéro de facture : un agent vérifiera le détail et, en cas d'erreur, corrigera la facture.""",
    ),
    (
        "probleme-reseau-mobile",
        "Pas de réseau, appels coupés ou internet mobile lent",
        """Si vous n'avez plus de réseau, essayez dans cet ordre : activez puis désactivez le mode avion ; redémarrez le téléphone ; retirez puis réinsérez la carte SIM ; testez la carte dans un autre téléphone ; vérifiez que la ligne n'est pas suspendue (page « Consommation »).

Si internet mobile est lent, vérifiez d'abord que vous n'avez pas dépassé la data de votre forfait, puis déplacez-vous à l'extérieur ou près d'une fenêtre : les murs épais affaiblissent le signal.

Si le problème persiste ou concerne tout votre quartier, déposez une réclamation « Réseau mobile » en précisant l'adresse, l'heure et le type de problème (appels, SMS ou data).""",
    ),
    (
        "fibre-panne-wifi",
        "Panne de fibre, box ou wifi instable",
        """En cas de panne de la fibre : vérifiez que la box est branchée et allumée ; un voyant rouge indique une coupure de la liaison. Débranchez la box pendant 30 secondes puis rebranchez-la et attendez 5 minutes. Vérifiez que le câble optique n'est ni plié ni débranché.

Pour un wifi instable ou faible : rapprochez-vous de la box, évitez les murs épais et les appareils qui perturbent le signal (micro-ondes), et utilisez un câble réseau pour les appareils fixes.

Si la panne persiste, déposez une réclamation « Internet / Fibre » en indiquant l'état des voyants de la box et l'heure de début de la panne.""",
    ),
    (
        "rendez-vous-technicien",
        "Installation de la fibre et rendez-vous technicien",
        """Pour planifier l'installation de la fibre ou l'intervention d'un technicien, déposez une réclamation dans la catégorie « Internet / Fibre » en indiquant votre adresse complète et vos disponibilités.

Un rendez-vous est proposé sous 5 jours ouvrés (information fictive). Une personne majeure doit être présente. Si le technicien ne se présente pas au rendez-vous, signalez-le dans une réclamation en précisant la date et l'heure prévues : un nouveau créneau est proposé en priorité.

L'éligibilité à la fibre dépend de votre immeuble : si elle n'est pas encore disponible, indiquez-le dans votre demande pour être prévenu dès le raccordement.""",
    ),
    (
        "deposer-reclamation",
        "Déposer une réclamation",
        """Pour déposer une réclamation : ouvrez « Mes réclamations », puis « Nouvelle réclamation ». Renseignez un sujet (5 à 150 caractères) et une description détaillée (20 à 3 000 caractères). Indiquez le numéro de ligne, les dates et les démarches déjà tentées.

La réclamation est classée automatiquement dans une catégorie (facturation, réseau mobile, internet/fibre, forfait/offre, SIM/activation, service client ou autre) et reçoit une priorité. Un agent peut corriger la catégorie.

Vous recevez une référence de la forme TCK-année-numéro pour suivre votre demande.""",
    ),
    (
        "suivre-reclamation",
        "Suivre une réclamation et comprendre ses statuts",
        """Dans « Mes réclamations », ouvrez un ticket pour voir la conversation avec l'agent et l'historique des statuts.

Les statuts sont :
- Ouvert : votre réclamation est enregistrée et attend une prise en charge.
- En cours : un agent la traite.
- En attente du client : l'agent a besoin d'une information ; répondez dans la conversation pour relancer le traitement.
- Résolu : une solution a été apportée ; vous pouvez rouvrir le ticket si le problème persiste.
- Clôturé : le dossier est terminé et ne peut plus être modifié.

Une première réponse est apportée sous 48 heures ouvrées (délai fictif).""",
    ),
    (
        "modifier-profil",
        "Modifier ses informations personnelles",
        """Dans la page « Mon profil », vous pouvez modifier votre nom complet et votre numéro de téléphone de contact, ainsi que votre mot de passe (8 caractères minimum, avec une minuscule, une majuscule et un chiffre).

L'adresse e-mail ne peut pas être modifiée directement : déposez une réclamation dans la catégorie « Autre » pour demander son changement. La suppression du compte se demande de la même manière.

Pour votre sécurité, utilisez un mot de passe unique et ne le communiquez à personne.""",
    ),
    (
        "securite-arnaques",
        "Sécurité : arnaques et messages suspects",
        """SmartConnect ne vous demandera jamais votre mot de passe, votre code PIN, votre code PUK ou un code reçu par SMS, ni par message, ni par téléphone.

Méfiez-vous des messages qui promettent un gain, un remboursement inattendu ou menacent de couper votre ligne, et des liens raccourcis. Ne cliquez pas : connectez-vous directement à votre espace client.

Si vous pensez avoir été victime d'une arnaque, changez votre mot de passe dans « Mon profil » et déposez une réclamation en urgence en décrivant ce qui s'est passé.""",
    ),
    (
        "contacter-support",
        "Contacter le support",
        """Le support SmartConnect fonctionne via votre espace client : l'assistant virtuel répond aux questions courantes à tout moment, et les réclamations sont traitées par des agents en jours ouvrés, du lundi au vendredi.

Si l'assistant ne trouve pas la réponse, il vous propose de déposer une réclamation. Pour une urgence (ligne volée, arnaque), décrivez-la explicitement : les demandes urgentes sont repérées automatiquement et passées en priorité.

Cette plateforme est un projet de démonstration : aucun numéro de téléphone réel n'y est associé.""",
    ),
]


def main() -> None:
    KB_DIR.mkdir(exist_ok=True)
    for slug, title, body in DOCUMENTS:
        content = f"---\ntitle: {title}\n---\n\n# {title}\n\n{body.strip()}\n"
        (KB_DIR / f"{slug}.md").write_text(content, encoding="utf-8")
    print(f"{len(DOCUMENTS)} documents écrits dans {KB_DIR}")


if __name__ == "__main__":
    main()
