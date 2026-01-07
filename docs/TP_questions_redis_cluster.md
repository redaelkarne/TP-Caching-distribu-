TP: Redis Cluster — Questions et exercices

Objectif
-------
Ce TP guide l'étudiant à travers la mise en place d'un Redis Cluster (sharding + réplication), l'intégration avec l'API FastAPI fournie, la réalisation de benchmarks comparatifs et la simulation d'une panne de nœud pour observer la tolérance.

Consignes générales
------------------
- Travaillez sur la branche `tp-redis-cluster` (ou créez-la).
- Utilisez les fichiers fournis dans le dépôt : `docker-compose.redis-cluster.yml`, `scripts/init-redis-cluster.sh`, `scripts/init-redis-cluster.ps1`, `app/`.
- Documentez vos commandes et captures d'écran (ou sorties terminal) dans un petit rapport.

Partie A — Installation et initialisation (configuration)
-------------------------------------------------------
1. Décrivez brièvement la différence entre Redis single-node et Redis Cluster (sharding + réplication). Pourquoi utiliser un cluster pour une API e‑commerce ?
2. Démarrez le compose multi-nœuds (`docker-compose.redis-cluster.yml`) et exécutez le script d'initialisation. Indiquez les commandes exactes et colllez la sortie de `CLUSTER NODES` après la création.
3. Expliquez le rôle de `--cluster-replicas 1` lors de la création du cluster. Que se passe-t-il si vous mettez `--cluster-replicas 2` ?

Partie B — Intégration avec l'API
---------------------------------
4. Indiquez quelles variables d'environnement doivent être définies pour que l'API utilise le Redis Cluster. Montrez la façon de les définir sous PowerShell.
5. Quelle classe ou fichier du projet a été modifié pour supporter un Redis Cluster ? Expliquez rapidement comment la logique choisit entre single-node et cluster.
6. Testez l'endpoint `GET /products/{id}` en mode cache (ex: `cache_strategy=redis_ttl`). Montrez la séquence de requêtes qui prouve qu'un premier appel charge depuis la DB et les appels suivants lisent depuis le cache.

Partie C — Observation du sharding et de la réplication
-------------------------------------------------------
7. Pour la clé `product:5`, calculez son slot Redis et montrez quel master le sert (utilisez `CLUSTER KEYSLOT` et `CLUSTER SLOTS`). Joignez les sorties.
8. Choisissez un master et affichez `INFO replication` sur ce master et sur son replica. Expliquez ce que vous observez.

Partie D — Benchmarks et comparaison
------------------------------------
9. Exécutez `scripts/bench.py` pour mesurer latence (Min / Avg / P95) en deux configurations :
   - a) API connectée à un Redis single-node (lancement d'un container `redis:7` simple).
   - b) API connectée au Redis Cluster multi-nœuds.
   Indiquez les commandes que vous avez lancées, les paramètres (`--concurrency`, `--requests`) et comparez les résultats. Interprétez les différences éventuelles.
10. Répétez les benchmarks en variant `cache_strategy` (`redis_basic`, `redis_ttl`, `inmemory_lru`) et commentez l'impact sur la latence.

Partie E — Simulation de panne et tolérance
-------------------------------------------
11. Arrêtez un nœud maître (par ex. `docker stop redis-node-2`) et :
    - a) montrez la sortie de `CLUSTER NODES` avant et après l'arrêt.
    - b) montrez si un replica a été promu (identifiez le nouvel état master/replica).
    - c) relancez `scripts/bench.py` pendant la panne et notez l'impact sur le taux de réussite et sur les latences.
12. Redémarrez le nœud arrêté, et décrivez la procédure et les sorties (`CLUSTER NODES`) montrant qu'il réintègre le cluster.

Partie F — Consistance et politiques d'écriture
----------------------------------------------
13. Expliquez la différence entre `write_through` et `write_back` telle qu'implémentée dans l'API. Quel est l'impact sur la latence d'écriture et sur la cohérence immédiate des données ?
14. Proposez un test concret pour démontrer l'écart de cohérence entre `write_through` et `write_back`. Indiquez les appels à effectuer et les sorties/observations attendues.

Partie G — Questions avancées (bonus)
-------------------------------------
15. Expliquez comment vous pourriez modifier les clés ou le schéma d'usage des clés pour garantir que deux clés atomiques (multi-key operations) soient sur le même slot (indice technique : hash tags).
16. Proposez une méthode pour mesurer l'overhead réseau ajouté par l'utilisation du cluster (par rapport au single-node) lors de lectures/écritures distribuées.

Livrables
---------
- Un fichier `rapport_tp_redis_cluster.md` contenant vos réponses, les commandes utilisées, les captures de sorties et une conclusion synthétique.
- Les résultats des benchmarks sous forme de tableaux ou copies de sorties.


Fin du TP
