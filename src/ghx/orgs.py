"""Fetch org profiles for owners of selected repos (company targeting)."""

from __future__ import annotations

from .gh import GraphQL


def fetch_orgs(gql: GraphQL, con, batch: int = 25) -> int:
    logins = [r[0] for r in con.execute(
        """SELECT DISTINCT owner FROM repos WHERE selected AND owner_type = 'Organization'
           AND owner NOT IN (SELECT login FROM orgs)""").fetchall()]
    n = 0
    for i in range(0, len(logins), batch):
        chunk = logins[i:i + batch]
        q = "query { {RATE} " + " ".join(
            f'o{j}: organization(login: "{l}") {{ login name description websiteUrl location email }}'
            for j, l in enumerate(chunk)) + " }"
        d = gql.query(q)
        rows = [(o["login"], o.get("name"), o.get("description"), o.get("websiteUrl"), o.get("location"), o.get("email"))
                for k, o in d.items() if k.startswith("o") and o]
        con.executemany("INSERT OR REPLACE INTO orgs (login, name, description, website, location, email) "
                        "VALUES (?,?,?,?,?,?)", rows)
        n += len(rows)
    return n
