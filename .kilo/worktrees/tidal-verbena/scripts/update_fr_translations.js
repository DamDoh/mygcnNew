const fs = require('fs');

// French translations for the 85 admin keys
const frTranslations = {
  'events.eventFull': "L'événement est complet",
  'admin.title': 'Tableau de bord administrateur',
  'admin.overview': 'Aperçu',
  'admin.users': 'Utilisateurs',
  'admin.content': 'Contenu',
  'admin.moderation': 'Modération',
  'admin.analytics': 'Analytique',
  'admin.reports': 'Rapports',
  'admin.totalUsers': 'Total utilisateurs',
  'admin.activeUsers': 'Utilisateurs actifs',
  'admin.totalPosts': 'Total publications',
  'admin.pendingReports': 'Rapports en attente',
  'admin.activeEvents': 'Événements actifs',
  'admin.adminsOnly': 'Administrateurs uniquement',
  'admin.allRoles': 'Tous les rôles',
  'admin.allSectors': 'Tous les secteurs',
  'admin.banUser': 'Bannir utilisateur',
  'admin.connectionsLabel': 'Connexions',
  'admin.geo.title': 'Sécurité geo-blocage',
  'admin.geo.rules': 'Règles',
  'admin.geo.addRule': 'Ajouter règle',
  'admin.geo.ruleAdded': 'Règle ajoutée',
  'admin.geo.ruleDeleted': 'Règle supprimée',
  'admin.geo.map': 'Carte',
  'admin.geo.logs': 'Journaux',
  'admin.geo.settings': 'Paramètres',
  'admin.geo.traffic': 'Trafic',
  'admin.geo.enableProtection': 'Activer protection',
  'admin.geo.blockMode': 'Mode blocage',
  'admin.geo.blacklist': 'Liste noire',
  'admin.geo.whitelist': 'Liste blanche',
  'admin.geo.notifications': 'Notifications',
  'admin.geo.logBlocked': 'Tentatives bloquées',
  'admin.geo.blockingRules': 'Règles de blocage',
  'admin.geo.noRules': 'Aucune règle',
  'admin.geo.type': 'Type',
  'admin.geo.value': 'Valeur',
  'admin.geo.action': 'Action',
  'admin.geo.country': 'Pays',
  'admin.geo.cidr': 'Plage CIDR',
  'admin.geo.ipAddress': 'Adresse IP',
  'admin.geo.countryCode': 'Code pays',
  'admin.geo.cidrRange': 'Plage CIDR',
  'admin.geo.selectCountry': 'Sélectionner pays',
  'admin.geo.block': 'Bloquer',
  'admin.geo.allow': 'Autoriser',
  'admin.geo.blockedAttempts': 'Tentatives bloquées',
  'admin.geo.noLogs': 'Pas de tentatives',
  'admin.geo.topCountries': 'Premiers pays',
  'admin.grantAdmin': 'Accorder admin',
  'admin.livingSolutions': 'Solutions de vie',
  'admin.nonAdmins': 'Non-admin',
  'admin.revokeAdmin': 'Révoquer admin',
  'admin.roleFilter': 'Rôle',
  'admin.rolePlaceholder': 'Rôle',
  'admin.searchPlaceholder': 'Rechercher...',
  'admin.sectorFilter': 'Secteur',
  'admin.sectorPlaceholder': 'Secteur',
  'admin.totalLeaders': 'Total leaders',
  'admin.unbanUser': 'Débannir',
  'admin.view2d': 'Vue 2D',
  'admin.view3d': 'Vue 3D',
  'admin.viewDetails': 'Voir détails',
  'admin.warRoomsLabel': 'Salles de guerre',
  'admin.translation.completion': 'Achèvement',
  'admin.translation.keys': 'Clés',
  'admin.translation.missing': 'Manquant',
  'admin.translation.searchKeys': 'Rechercher clés',
  'admin.translation.allTranslated': 'Tout traduit',
  'admin.translation.translate': 'Traduire',
  'admin.translation.showMore': 'Plus',
  'admin.translation.showing': 'Affichage',
  'admin.translation.of': 'de',
  'admin.translation.untranslatedKeys': 'Clés non traduites',
  'admin.translation.fetchError': 'Erreur de chargement',
  'admin.translation.noData': 'Aucune donnée',
  'admin.translation.languages': 'Langues',
  'admin.translation.totalKeys': 'Total clés',
  'admin.translation.avgCompletion': 'Moyenne',
  'admin.translation.overall': 'Global',
  'admin.translation.overview': 'Aperçu',
  'admin.translation.missingKeys': 'Clés manquantes',
  'admin.translation.languageCompletion': 'Achèvement langue',
  'admin.translation.byCompletion': 'Par achèvement',
  'admin.translation.byName': 'Par nom'
};

function setValue(obj, path, value) {
  const parts = path.split('.');
  let current = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    const p = parts[i];
    if (!current[p]) current[p] = {};
    current = current[p];
  }
  current[parts[parts.length - 1]] = value;
}

const fr = JSON.parse(fs.readFileSync('./fr.json', 'utf8'));
for (const [key, value] of Object.entries(frTranslations)) {
  setValue(fr, key, value);
}
fs.writeFileSync('./fr.json', JSON.stringify(fr, null, 2) + '\n');
console.log('French translations added to fr.json');