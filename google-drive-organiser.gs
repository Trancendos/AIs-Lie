/**
 * Trancendos Google Drive Organiser
 * Google Apps Script — runs entirely in the cloud, no local setup required.
 *
 * HOW TO USE:
 * 1. Go to script.google.com (sign in with your Google account)
 * 2. Click "New project"
 * 3. Paste this entire file, replacing all existing code
 * 4. Click the floppy disk icon to save
 * 5. Select "organiseDrive" from the function dropdown
 * 6. Click Run (you'll be asked to authorise Drive access — approve it)
 * 7. Check the Execution log (View > Logs) for progress
 *
 * The script is NON-DESTRUCTIVE by default (DRY_RUN = true).
 * Set DRY_RUN = false to actually move files.
 */

// ─────────────────────────────────────────────────────────────────────────────
// CONFIGURATION
// ─────────────────────────────────────────────────────────────────────────────

const DRY_RUN = true; // Set to false to actually move files

const FOLDER_STRUCTURE = {
  'TRANCENDOS': {
    '01 — Governance & TIGA': [],
    '02 — Architecture & Design': [],
    '03 — Research & Strategy': [],
    '04 — Technical Implementation': [],
    '05 — Prompts & Templates': [],
    '06 — Audit Logs & Session Records': [],
  },
  'THALES': {
    '01 — Performance & Objectives': [],
    '02 — Incident Management': [],
    '03 — Email & Comms Templates': [],
    '04 — Reports & Documentation': [],
  },
  'PERSONAL': {
    'Music Library': [],
    'Creative Projects': [],
    'General & Admin': [],
  },
  '_ARCHIVE': {
    'Duplicates': [],
    'Agent Artifacts': [],
    'Unsorted Inbox': [],
  },
};

// File routing rules — matches against document title (case-insensitive)
const ROUTING_RULES = [
  // TRANCENDOS — Governance
  { pattern: /tiga|magna carta|bill of arcadia|declaration of infinity|ai canon/i,
    folder: 'TRANCENDOS/01 — Governance & TIGA' },

  // TRANCENDOS — Architecture
  { pattern: /architecture|erd|arcadia|infinity os|nanoservice|docutari|documan/i,
    folder: 'TRANCENDOS/02 — Architecture & Design' },

  // TRANCENDOS — Research & Strategy
  { pattern: /ai integration framework|gap analysis|swot|2060 strategy|ai.strategy.research/i,
    folder: 'TRANCENDOS/03 — Research & Strategy' },

  // TRANCENDOS — Technical Implementation
  { pattern: /technical.implementation|luminous|terminal session|tauri|vite.ninon/i,
    folder: 'TRANCENDOS/04 — Technical Implementation' },

  // TRANCENDOS — Prompts & Templates
  { pattern: /prompt.library|notion.product.template/i,
    folder: 'TRANCENDOS/05 — Prompts & Templates' },

  // THALES — Email Templates
  { pattern: /bodytemplate|overdue incident|inspection.*report|incident.*closed|incident.*assigned/i,
    folder: 'THALES/03 — Email & Comms Templates' },

  // _ARCHIVE — Duplicates
  { pattern: /^copy of /i,
    folder: '_ARCHIVE/Duplicates' },

  // _ARCHIVE — Agent Artifacts
  { pattern: /^\+el\.sizeW$|^\+step$|^-422a496d$|^\.agent_hooks$/,
    folder: '_ARCHIVE/Agent Artifacts' },
];

// ─────────────────────────────────────────────────────────────────────────────
// MAIN FUNCTION
// ─────────────────────────────────────────────────────────────────────────────

function organiseDrive() {
  Logger.log('=== Trancendos Drive Organiser ===');
  Logger.log('DRY_RUN: ' + DRY_RUN);
  Logger.log('');

  // Step 1: Create folder structure
  const folderMap = createFolderStructure();

  // Step 2: Scan all files and route them
  scanAndRoute(folderMap);

  Logger.log('');
  Logger.log('=== Done ===');
  if (DRY_RUN) {
    Logger.log('No files were moved. Set DRY_RUN = false to apply changes.');
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// FOLDER CREATION
// ─────────────────────────────────────────────────────────────────────────────

function createFolderStructure() {
  const root = DriveApp.getRootFolder();
  const folderMap = {};

  for (const [domain, subfolders] of Object.entries(FOLDER_STRUCTURE)) {
    const domainFolder = getOrCreateFolder(root, domain);
    folderMap[domain] = domainFolder;

    for (const subfolder of Object.keys(subfolders)) {
      const sub = getOrCreateFolder(domainFolder, subfolder);
      folderMap[`${domain}/${subfolder}`] = sub;
    }
  }

  Logger.log('Folder structure ready.');
  return folderMap;
}

function getOrCreateFolder(parent, name) {
  const existing = parent.getFoldersByName(name);
  if (existing.hasNext()) {
    return existing.next();
  }
  if (DRY_RUN) {
    Logger.log('[DRY RUN] Would create folder: ' + name);
    return null;
  }
  Logger.log('Creating folder: ' + name);
  return parent.createFolder(name);
}

// ─────────────────────────────────────────────────────────────────────────────
// FILE SCANNING & ROUTING
// ─────────────────────────────────────────────────────────────────────────────

function scanAndRoute(folderMap) {
  const root = DriveApp.getRootFolder();
  const files = root.getFiles();
  let moved = 0;
  let skipped = 0;
  let unmatched = 0;

  while (files.hasNext()) {
    const file = files.next();
    const name = file.getName();
    const destination = routeFile(name);

    if (!destination) {
      Logger.log('[UNMATCHED] ' + name + ' → Unsorted Inbox');
      if (!DRY_RUN && folderMap['_ARCHIVE/Unsorted Inbox']) {
        file.moveTo(folderMap['_ARCHIVE/Unsorted Inbox']);
      }
      unmatched++;
      continue;
    }

    const targetFolder = folderMap[destination];
    if (!targetFolder) {
      Logger.log('[SKIP] Could not resolve folder: ' + destination + ' for: ' + name);
      skipped++;
      continue;
    }

    Logger.log('[MOVE] "' + name + '" → ' + destination);
    if (!DRY_RUN) {
      file.moveTo(targetFolder);
    }
    moved++;
  }

  Logger.log('');
  Logger.log('Summary: ' + moved + ' moved, ' + unmatched + ' → Unsorted, ' + skipped + ' skipped');
}

function routeFile(filename) {
  for (const rule of ROUTING_RULES) {
    if (rule.pattern.test(filename)) {
      return rule.folder;
    }
  }
  return null; // will go to Unsorted Inbox
}

// ─────────────────────────────────────────────────────────────────────────────
// UTILITY: Print current structure (run this to audit before moving anything)
// ─────────────────────────────────────────────────────────────────────────────

function auditDrive() {
  Logger.log('=== Drive Audit ===');
  const root = DriveApp.getRootFolder();
  const files = root.getFiles();
  const results = [];

  while (files.hasNext()) {
    const file = files.next();
    const name = file.getName();
    const dest = routeFile(name) || '_ARCHIVE/Unsorted Inbox';
    results.push({ name, dest });
  }

  results.sort((a, b) => a.dest.localeCompare(b.dest));
  results.forEach(r => Logger.log(r.dest + '  |  ' + r.name));
  Logger.log('Total: ' + results.length + ' files');
}
