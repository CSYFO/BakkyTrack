"""Identification locale de comptes connus dans le match courant.

La Stats API ne fournit ni le titre Developer ni la présence globale.
La liste doit donc contenir des PrimaryId vérifiés par l'utilisateur.
"""


def account_key(primary_id):
    """Ignore seulement le suffixe splitscreen du PrimaryId Stats API."""
    parts = str(primary_id).strip().split("|")
    if len(parts) < 2 or not parts[0] or not parts[1]:
        return ""
    return f"{parts[0].casefold()}|{parts[1].casefold()}"


def parse_developer_accounts(raw):
    """Une ligne par compte : Platform|Uid[|0] ; nom facultatif."""
    accounts = {}
    for line in str(raw or "").splitlines():
        identifier, _, label = line.partition(";")
        key = account_key(identifier)
        if key:
            accounts[key] = label.strip() or identifier.strip()
    return accounts


def developers_in_match(players, raw):
    accounts = parse_developer_accounts(raw)
    return {
        key: player.get("Name") or label
        for player in players
        if isinstance(player, dict)
        for key in [account_key(player.get("PrimaryId", ""))]
        if key in accounts
        for label in [accounts[key]]
    }
