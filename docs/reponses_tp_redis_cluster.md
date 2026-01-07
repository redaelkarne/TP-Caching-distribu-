# Réponses TP: Redis Cluster — Questions et exercices


---

## Partie A — Installation et initialisation (configuration)

### Question 1
**Décrivez brièvement la différence entre Redis single-node et Redis Cluster (sharding + réplication). Pourquoi utiliser un cluster pour une API e‑commerce ?**

**Réponse:**

- **Redis single-node:** Une seule instance Redis qui gère toutes les données. Limitations en termes de capacité mémoire, performances et tolérance aux pannes.

- **Redis Cluster:** Architecture distribuée avec :
  - **Sharding:** Les données sont réparties sur plusieurs nœuds (16384 slots). Permet de scaler horizontalement.
  - **Réplication:** Chaque master a des replicas pour la haute disponibilité.

**Pourquoi pour l'e-commerce:**
- Scalabilité pour gérer un grand volume de produits/sessions
- Haute disponibilité (pas de point unique de défaillance)
- Meilleures performances avec distribution de charge
- Tolérance aux pannes critiques pour un système e-commerce

---

### Question 2
**Démarrez le compose multi-nœuds (`docker-compose.redis-cluster.yml`) et exécutez le script d'initialisation. Indiquez les commandes exactes et collez la sortie de `CLUSTER NODES` après la création.**

**Commandes exécutées:**
```bash
# Démarrage du cluster
docker-compose -f docker-compose.redis-cluster.yml up -d

# Initialisation (Windows PowerShell)
.\scripts\init-redis-cluster.ps1

# OU (Linux/Mac)
./scripts/init-redis-cluster.sh

# Vérification
docker exec -it redis-node-1 redis-cli CLUSTER NODES
```

**Sortie de `CLUSTER NODES`:**
```
[Collez ici la sortie de la commande]
```

---

### Question 3
**Expliquez le rôle de `--cluster-replicas 1` lors de la création du cluster. Que se passe-t-il si vous mettez `--cluster-replicas 2` ?**

**Réponse:**

`--cluster-replicas 1` signifie que chaque nœud master aura 1 replica (copie de sauvegarde).

**Avec `--cluster-replicas 1`:**
- Configuration: 3 masters + 3 replicas (6 nœuds total)
- Chaque master a 1 replica pour la redondance
- Tolérance: 1 nœud peut tomber par groupe master/replica

**Avec `--cluster-replicas 2`:**
- Configuration: 2 masters + 4 replicas (6 nœuds total avec 6 nœuds)
- OU besoin de 9 nœuds (3 masters + 6 replicas)
- Meilleure tolérance aux pannes (2 nœuds peuvent tomber par groupe)
- Plus de redondance mais moins de sharding

---

## Partie B — Intégration avec l'API

### Question 4
**Indiquez quelles variables d'environnement doivent être définies pour que l'API utilise le Redis Cluster. Montrez la façon de les définir sous PowerShell.**

**Variables nécessaires:**
- `REDIS_CLUSTER_ENABLED=true`
- `REDIS_CLUSTER_NODES=redis-node-1:7001,redis-node-2:7002,redis-node-3:7003,redis-node-4:7004,redis-node-5:7005,redis-node-6:7006`

**Configuration PowerShell:**
```powershell
$env:REDIS_CLUSTER_ENABLED="true"
$env:REDIS_CLUSTER_NODES="redis-node-1:7001,redis-node-2:7002,redis-node-3:7003,redis-node-4:7004,redis-node-5:7005,redis-node-6:7006"

# Vérification
echo $env:REDIS_CLUSTER_ENABLED
echo $env:REDIS_CLUSTER_NODES
```

---

### Question 5
**Quelle classe ou fichier du projet a été modifié pour supporter un Redis Cluster ? Expliquez rapidement comment la logique choisit entre single-node et cluster.**

**Fichier modifié:** `app/cache.py`

**Explication:**

Le fichier vérifie la variable d'environnement `REDIS_CLUSTER_ENABLED`:
- Si `true` → Utilise `RedisCluster` (redis-py-cluster)
- Si `false` ou absent → Utilise `Redis` (client standard)

Exemple de logique:
```python
if os.getenv("REDIS_CLUSTER_ENABLED", "false").lower() == "true":
    client = RedisCluster(startup_nodes=[...])
else:
    client = Redis(host=..., port=...)
```

---

### Question 6
**Testez l'endpoint `GET /products/{id}` en mode cache (ex: `cache_strategy=redis_ttl`). Montrez la séquence de requêtes qui prouve qu'un premier appel charge depuis la DB et les appels suivants lisent depuis le cache.**

**Commandes:**
```bash
# Premier appel (cache MISS - charge depuis DB)
curl "http://localhost:8000/products/5?cache_strategy=redis_ttl"

# Deuxième appel (cache HIT - lecture depuis Redis)
curl "http://localhost:8000/products/5?cache_strategy=redis_ttl"

# Troisième appel (cache HIT)
curl "http://localhost:8000/products/5?cache_strategy=redis_ttl"
```

**Observations:**
```
[Collez ici les temps de réponse et les logs montrant:]
- 1er appel: temps plus long (ex: 50ms) - DB query
- 2ème appel: temps réduit (ex: 5ms) - cache hit
- 3ème appel: temps similaire au 2ème - cache hit
```

---

## Partie C — Observation du sharding et de la réplication

### Question 7
**Pour la clé `product:5`, calculez son slot Redis et montrez quel master le sert (utilisez `CLUSTER KEYSLOT` et `CLUSTER SLOTS`). Joignez les sorties.**

**Commandes:**
```bash
# Calcul du slot
docker exec -it redis-node-1 redis-cli CLUSTER KEYSLOT "product:5"

# Affichage de la répartition des slots
docker exec -it redis-node-1 redis-cli CLUSTER SLOTS
```

**Sortie `CLUSTER KEYSLOT`:**
```
[Collez ici le numéro de slot, ex: 12345]
```

**Sortie `CLUSTER SLOTS`:**
```
[Collez ici la sortie montrant quel master (node-X) gère ce slot]
```

**Conclusion:** La clé `product:5` est dans le slot [numéro] géré par le master [node-X].

---

### Question 8
**Choisissez un master et affichez `INFO replication` sur ce master et sur son replica. Expliquez ce que vous observez.**

**Commandes:**
```bash
# Sur le master (par ex. redis-node-1)
docker exec -it redis-node-1 redis-cli INFO replication

# Sur son replica (par ex. redis-node-4)
docker exec -it redis-node-4 redis-cli INFO replication
```

**Sortie Master:**
```
[Collez ici la sortie]
```

**Sortie Replica:**
```
[Collez ici la sortie]
```

**Observations:**
- **Master:** role=master, connected_slaves=1, indique qu'il a des replicas connectés
- **Replica:** role=slave, master_host et master_port pointent vers le master, master_link_status=up
- Le replica synchronise les données du master en temps réel

---

## Partie D — Benchmarks et comparaison

### Question 9
**Exécutez `scripts/bench.py` pour mesurer latence (Min / Avg / P95) en deux configurations. Indiquez les commandes que vous avez lancées, les paramètres et comparez les résultats.**

**Configuration a) Redis single-node:**
```bash
# Lancement du single-node
docker run -d --name redis-single -p 6379:6379 redis:7

# Configuration de l'API
$env:REDIS_CLUSTER_ENABLED="false"
$env:REDIS_HOST="localhost"
$env:REDIS_PORT="6379"

# Benchmark
python scripts/bench.py --concurrency 10 --requests 1000
```

**Résultats single-node:**
```
[Collez ici les résultats: Min, Avg, P95, Max]
```

**Configuration b) Redis Cluster:**
```bash
# Configuration de l'API pour le cluster
$env:REDIS_CLUSTER_ENABLED="true"
$env:REDIS_CLUSTER_NODES="redis-node-1:7001,redis-node-2:7002,redis-node-3:7003"

# Benchmark
python scripts/bench.py --concurrency 10 --requests 1000
```

**Résultats cluster:**
```
[Collez ici les résultats: Min, Avg, P95, Max]
```

**Comparaison et interprétation:**

| Métrique | Single-node | Cluster | Différence |
|----------|-------------|---------|------------|
| Min      | [X] ms      | [Y] ms  | [±Z] ms    |
| Avg      | [X] ms      | [Y] ms  | [±Z] ms    |
| P95      | [X] ms      | [Y] ms  | [±Z] ms    |
| Max      | [X] ms      | [Y] ms  | [±Z] ms    |

**Interprétation:**
- Le cluster peut avoir une latence légèrement supérieure due à la redirection de slots
- Mais offre une meilleure scalabilité et tolérance aux pannes
- Les différences dépendent de la répartition des clés et de la charge

---

### Question 10
**Répétez les benchmarks en variant `cache_strategy` et commentez l'impact sur la latence.**

**Commandes:**
```bash
# Test redis_basic
python scripts/bench.py --concurrency 10 --requests 1000 --cache-strategy redis_basic

# Test redis_ttl
python scripts/bench.py --concurrency 10 --requests 1000 --cache-strategy redis_ttl

# Test inmemory_lru
python scripts/bench.py --concurrency 10 --requests 1000 --cache-strategy inmemory_lru
```

**Résultats comparatifs:**

| Strategy      | Min   | Avg   | P95   | Commentaire                           |
|---------------|-------|-------|-------|---------------------------------------|
| redis_basic   | [X]ms | [X]ms | [X]ms | [Votre analyse]                       |
| redis_ttl     | [X]ms | [X]ms | [X]ms | [Votre analyse]                       |
| inmemory_lru  | [X]ms | [X]ms | [X]ms | Plus rapide (pas de réseau)           |

**Analyse:**
- `inmemory_lru`: Le plus rapide (pas de latence réseau)
- `redis_basic` vs `redis_ttl`: Performances similaires, TTL ajoute gestion d'expiration
- Trade-off: inmemory = rapide mais pas partagé entre instances

---

## Partie E — Simulation de panne et tolérance

### Question 11
**Arrêtez un nœud maître et observez le comportement du cluster.**

**a) Sortie `CLUSTER NODES` avant et après l'arrêt:**

**Avant l'arrêt:**
```bash
docker exec -it redis-node-1 redis-cli CLUSTER NODES
```
```
[Collez ici la sortie]
```

**Arrêt du master:**
```bash
docker stop redis-node-2
```

**Après l'arrêt (attendez ~15 secondes):**
```bash
docker exec -it redis-node-1 redis-cli CLUSTER NODES
```
```
[Collez ici la sortie]
```

**b) Promotion d'un replica:**

Le replica [node-X] a été promu en master pour remplacer [node-2].
On observe:
- Le nœud arrêté est marqué comme `fail`
- Son ancien replica est maintenant `master`
- Les slots précédemment gérés par node-2 sont maintenant sur le nouveau master

**c) Impact sur les benchmarks pendant la panne:**

```bash
python scripts/bench.py --concurrency 10 --requests 1000
```

**Résultats:**
```
[Collez les résultats]
```

**Observations:**
- Taux de réussite: [X]% (devrait rester à ~100% après failover)
- Latence: peut être temporairement affectée pendant la transition
- Le cluster reste opérationnel grâce à la réplication

---

### Question 12
**Redémarrez le nœud arrêté et décrivez la procédure et les sorties.**

**Procédure:**
```bash
# Redémarrage
docker start redis-node-2

# Attendre quelques secondes pour la resynchronisation

# Vérification
docker exec -it redis-node-1 redis-cli CLUSTER NODES
```

**Sortie `CLUSTER NODES` après redémarrage:**
```
[Collez ici la sortie]
```

**Observations:**
- Le nœud redémarré réintègre le cluster
- Il devient **replica** du nouveau master (celui qui a été promu)
- L'état passe de `fail` à `slave` ou `replica`
- Le cluster se réorganise automatiquement

---

## Partie F — Consistance et politiques d'écriture

### Question 13
**Expliquez la différence entre `write_through` et `write_back`. Impact sur latence et cohérence.**

**Réponse:**

**Write-through:**
- L'écriture est faite **synchroniquement** dans la DB ET le cache
- Séquence: DB d'abord → puis cache
- **Avantages:**
  - Cohérence immédiate garantie
  - Données toujours synchronisées
- **Inconvénients:**
  - Latence d'écriture plus élevée (deux opérations)
  - Impacte les performances d'écriture

**Write-back (ou write-behind):**
- L'écriture est faite **d'abord dans le cache**
- DB mise à jour de manière asynchrone (ou plus tard)
- **Avantages:**
  - Latence d'écriture très faible
  - Meilleures performances
- **Inconvénients:**
  - Risque de perte de données si crash avant sync
  - Incohérence temporaire entre cache et DB

**Tableau comparatif:**

| Aspect               | Write-through     | Write-back        |
|----------------------|-------------------|-------------------|
| Latence écriture     | Élevée            | Faible            |
| Cohérence            | Immédiate         | Éventuelle        |
| Risque perte données | Non               | Oui (temporaire)  |
| Cas d'usage          | Données critiques | Haute performance |

---

### Question 14
**Proposez un test concret pour démontrer l'écart de cohérence entre `write_through` et `write_back`.**

**Test proposé:**

**Étape 1: Write-through**
```bash
# 1. Créer/Modifier un produit avec write_through
curl -X POST "http://localhost:8000/products" \
  -H "Content-Type: application/json" \
  -d '{"name":"TestProduct","price":99.99,"write_policy":"write_through"}'

# 2. Immédiatement vérifier dans le cache
docker exec redis-node-1 redis-cli GET "product:123"

# 3. Vérifier dans la DB
curl "http://localhost:8000/products/123?cache_strategy=none"
```

**Résultat attendu:** Les deux contiennent les mêmes données immédiatement.

**Étape 2: Write-back**
```bash
# 1. Créer/Modifier avec write_back
curl -X POST "http://localhost:8000/products" \
  -H "Content-Type: application/json" \
  -d '{"name":"TestProduct2","price":199.99,"write_policy":"write_back"}'

# 2. Immédiatement vérifier dans le cache
docker exec redis-node-1 redis-cli GET "product:124"

# 3. Immédiatement vérifier dans la DB (désactiver cache)
curl "http://localhost:8000/products/124?cache_strategy=none"

# 4. Attendre quelques secondes et vérifier à nouveau la DB
sleep 5
curl "http://localhost:8000/products/124?cache_strategy=none"
```

**Résultat attendu:** 
- Cache contient les nouvelles données immédiatement
- DB peut ne pas avoir les données tout de suite (write_back)
- Après délai, DB est synchronisée

**Observations attendues:**
```
[Documentez ici les différences de timing et de cohérence observées]
```

---

## Partie G — Questions avancées (bonus)

### Question 15
**Expliquez comment garantir que deux clés soient sur le même slot (hash tags).**

**Réponse:**

Les **hash tags** permettent de forcer plusieurs clés à être hashées dans le même slot.

**Syntaxe:** `{tag}` - seule la partie entre accolades est utilisée pour le calcul du slot.

**Exemples:**
```
user:{1000}:profile   → hash de "1000"
user:{1000}:settings  → hash de "1000"
user:{1000}:cart      → hash de "1000"
```

Toutes ces clés iront dans le même slot car elles partagent le tag `{1000}`.

**Cas d'usage:**
- Transactions multi-clés (MULTI/EXEC)
- Opérations atomiques sur des données liées
- Garantir que des données d'un même utilisateur soient colocalisées

**Exemple concret pour e-commerce:**
```python
# Produits d'une même catégorie sur le même slot
product:{electronics}:laptop1
product:{electronics}:laptop2
product:{electronics}:phone1

# Ou pour un utilisateur
order:{user:123}:current
order:{user:123}:history
cart:{user:123}:items
```

**Avantage:** Permet d'utiliser des commandes multi-clés même en cluster.

**Attention:** Peut créer un déséquilibre si trop de clés utilisent le même tag.

---

### Question 16
**Proposez une méthode pour mesurer l'overhead réseau du cluster vs single-node.**

**Méthode proposée:**

**1. Setup de test:**
```bash
# Créer deux environnements identiques
# - Environment A: Redis single-node
# - Environment B: Redis cluster

# Utiliser les mêmes données de test
python scripts/load_data.py --products 1000
```

**2. Mesure de latence réseau pure:**
```bash
# Test ping Redis
docker exec redis-node-1 redis-cli --latency

# VS single node
docker exec redis-single redis-cli --latency
```

**3. Benchmark avec tracing:**
```python
# Modifier bench.py pour mesurer:
import time

def measure_with_breakdown():
    t_start = time.perf_counter()
    
    # Temps réseau + traitement Redis
    response = redis_client.get(key)
    
    t_redis = time.perf_counter()
    
    # Calculer overhead
    redis_time = t_redis - t_start
    
    return redis_time
```

**4. Tests spécifiques pour le cluster:**
```python
# Test 1: Clés sur le même slot (pas de redirection)
for key in same_slot_keys:
    measure_latency(key)

# Test 2: Clés sur différents slots (avec redirections)
for key in different_slot_keys:
    measure_latency(key)
```

**5. Métriques à collecter:**

| Métrique                    | Single-node | Cluster | Overhead |
|-----------------------------|-------------|---------|----------|
| Latence moyenne (ms)        | [X]         | [Y]     | [Y-X]    |
| Latence redirections (ms)   | N/A         | [Z]     | [Z]      |
| Bande passante (MB/s)       | [X]         | [Y]     | [...]    |
| Nb appels réseau par req    | 1           | 1-2     | 0-1      |

**6. Outils de mesure:**
```bash
# Utiliser tcpdump ou Wireshark
tcpdump -i lo port 7001 -w cluster_traffic.pcap

# Analyser avec redis-cli
redis-cli --latency-history

# Ou avec custom script
python scripts/network_overhead_test.py
```

**Résultats attendus:**
- Overhead de 1-5ms pour les redirections de slots
- Légère augmentation due au protocole cluster
- Trade-off acceptable pour la scalabilité gagnée

---

## Conclusion

### Synthèse des apprentissages

**Points clés:**
1. Redis Cluster offre scalabilité et haute disponibilité via sharding et réplication
2. Le failover automatique maintient la disponibilité lors de pannes
3. Les stratégies de cache ont des impacts différents sur les performances
4. Les politiques d'écriture (write-through vs write-back) sont des trade-offs entre cohérence et performance
5. Les hash tags permettent de gérer des opérations multi-clés en cluster

**Observations:**
- [Vos observations personnelles]
- [Difficultés rencontrées]
- [Solutions trouvées]

**Recommandations pour un système e-commerce en production:**
- Utiliser Redis Cluster pour la scalabilité
- Privilégier write-through pour les données critiques (commandes, paiements)
- Utiliser write-back pour les données moins critiques (vues de produits, stats)
- Monitorer les performances et ajuster la configuration
- Mettre en place un système de backup régulier

---

**Fin du rapport**
