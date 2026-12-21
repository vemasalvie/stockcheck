# Tang's defense Q&A — Backend

Use these answers to explain the implementation in your own words. Demonstrate
the code or a request when asked; do not claim frontend or second-laptop tests
were completed until the team records them.

1. **Why three tiers?** React owns screens and charts, Django owns business rules
   and permissions, and SQLite stores persistent data. React calls JSON endpoints
   and never reads the database directly.
2. **What are the five tables?** Users record transactions. Products belong to one
   category and one supplier. A product has many transactions. Supplier lead time
   and product buffer days are inputs to forecasts, not stored forecast results.
3. **Why a custom User before the first migration?** AUTH_USER_MODEL must refer to
   our account model from the start, so transaction foreign keys reference the
   correct table. Email is the login identifier; username is removed.
4. **How are passwords stored?** User.set_password uses Django BCryptSHA256. The
   database stores an encoded hash. The API never returns that field. Demo
   credentials come from an ignored environment file, not committed Python code.
5. **How does login work?** Validate email/password, authenticate the active user,
   issue a signed JWT with a 60-minute expiry and the current token_version.
   Protected calls send Authorization: Bearer followed by that token.
6. **How does logout revoke tokens?** Increment the account's token_version. Every
   protected request compares the JWT version against the database. All earlier
   tokens fail, even if their expiration time has not arrived.
7. **Can a user make themselves ADMIN?** Registration rejects a role field and
   always creates USER. Only an ADMIN endpoint can change role or is_active.
   Role checks read the database; hiding a React button is insufficient.
8. **How do you prevent the last ADMIN being blocked?** Check for another active
   ADMIN and perform the mutation in the same SQLite IMMEDIATE transaction.
   Refuse the operation with 409 if it would remove the last active ADMIN.
9. **How do stock and history stay consistent?** A conditional UPDATE changes
   stock and one history INSERT records the movement inside transaction.atomic.
   If the insert fails, the update rolls back. Sales additionally require stock
   at least equal to quantity. SQLite IMMEDIATE mode serializes writers.
10. **Why not just SELECT FOR UPDATE?** SQLite does not implement that row-lock
    behavior. The project uses IMMEDIATE transactions and conditional updates
    instead. Do not claim SQLite has the same row locking as PostgreSQL.
11. **Why is user_id rejected on transaction input?** The server uses the logged-in
    account. Accepting a client-selected user would allow impersonated history.
12. **Why deactivate products with history?** It preserves the audit trail.
    Referenced categories/suppliers cannot be deleted; their foreign keys use
    PROTECT. Transactions have no update/delete endpoint.
13. **Why integer fen?** It stores exact currency amounts as whole units. Divide
    by 100 for CNY display. Quantities are whole units as well.
14. **Why does seed_demo not replay sales?** The supplied JSON current_stock is
    already the final stock after historical sales. Subtracting them again would
    create incorrect stock. The command imports snapshot plus history directly
    and refuses a nonempty database, so reruns never duplicate or reset data.
15. **How do forecasts work?** A complete seven-day window gives daily demand
    equal to sales divided by seven. Reorder point is ceil(demand × (lead time +
    buffer days)); shortage is max(0, ceil(demand × lead time − stock)). The engine
    and response builders are Alvi's contribution; Django adapts model rows.
16. **Does a simulation save anything?** No. The endpoint returns baseline and
    simulated metrics with saved=false. Tests compare stock/history before and
    after the request. Missing history gives NO_FORECAST.
17. **What proves reliability?** Django tests inject an error between the stock
    update and history insert. verify_backend.py also performs real HTTP calls,
    restarts the server, checks persisted rows and rebuilds an empty SQLite DB
    from schema.sql. The verification record lists the exact executed results.
18. **Is this the complete final app?** This is Tang's backend contribution. Poom
    owns React, wireframes and the final D-2 assembly. The team must still record
    final UI, Python 3.13, offline and second-laptop checks where pending.
