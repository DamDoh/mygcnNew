"""
Advanced fuzzy matching and query expansion for enterprise search
Supports n-gram matching, phonetic encoding, and synonym expansion
"""
import re
from typing import List, Set
from dataclasses import dataclass


@dataclass
class FuzzyMatchResult:
    """Result of fuzzy matching"""
    matched: bool
    distance: int
    suggestions: List[str]


class FuzzyMatcher:
    """Advanced fuzzy matching for search queries"""
    
    @staticmethod
    def generate_ngrams(text: str, min_len: int = 2, max_len: int = 5) -> List[str]:
        """Generate character n-grams for partial matching"""
        if not text or len(text) < min_len:
            return []
        
        text = text.lower().strip()
        ngrams = []
        
        for n in range(min_len, min(max_len + 1, len(text) + 1)):
            for i in range(len(text) - n + 1):
                ngrams.append(text[i:i+n])
        
        return list(set(ngrams))
    
    @staticmethod
    def generate_phonetic(text: str) -> List[str]:
        """Generate Soundex phonetic codes"""
        if not text:
            return []
        
        def soundex(word: str) -> str:
            if not word:
                return "0000"
            word = word.upper()
            code = word[0]
            mapping = {
                'BFPV': '1', 'CGJKQSXZ': '2', 'DT': '3',
                'L': '4', 'MN': '5', 'R': '6'
            }
            for char in word[1:]:
                for letters, digit in mapping.items():
                    if char in letters:
                        if digit != code[-1] if code else True:
                            code += digit
                        break
            return code.ljust(4, '0')[:4]
        
        return [soundex(w) for w in text.split() if w]
    
    @staticmethod
    def levenshtein_distance(s1: str, s2: str) -> int:
        """Calculate Levenshtein distance between two strings"""
        if len(s1) < len(s2):
            return FuzzyMatcher.levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = list(range(len(s2) + 1))
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]
    
    @staticmethod
    def is_fuzzy_match(s1: str, s2: str, max_distance: int = 2) -> bool:
        """Check if two strings match with allowed typos"""
        if s1.lower() == s2.lower():
            return True
        return FuzzyMatcher.levenshtein_distance(s1.lower(), s2.lower()) <= max_distance
    
    @staticmethod
    def find_closest_matches(query: str, candidates: List[str], limit: int = 5) -> List[str]:
        """Find closest matching strings from a list"""
        scored = []
        for cand in candidates:
            dist = FuzzyMatcher.levenshtein_distance(query.lower(), cand.lower())
            scored.append((cand, dist))
        
        scored.sort(key=lambda x: x[1])
        return [cand for cand, dist in scored[:limit] if dist <= 2]


class SynonymExpander:
    """Query expansion with synonyms"""
    
    # Comprehensive synonym dictionary organized by category
    SYNONYMS = {
        # Action verbs - create & build
        'create': ['build', 'make', 'develop', 'design', 'construct', 'produce', 'generate', 'craft', 'form', 'establish'],
        'build': ['construct', 'create', 'develop', 'assemble', 'erect', 'set up', 'found'],
        'make': ['create', 'produce', 'form', 'construct', 'generate'],
        'develop': ['create', 'build', 'grow', 'evolve', 'improve', 'expand'],
        'design': ['plan', 'create', 'draft', 'sketch', 'architect'],
        
        # Help & support
        'help': ['assist', 'support', 'aid', 'guide', 'help', 'serve', 'facilitate', 'advise'],
        'support': ['help', 'back', 'endorse', 'maintain', 'sustain'],
        'assist': ['help', 'aid', 'support', 'lend a hand', 'serve'],
        'guide': ['lead', 'direct', 'help', 'show', 'instruct'],
        
        # Learning & discovery
        'learn': ['study', 'understand', 'master', 'explore', 'discover', 'grasp', 'comprehend', 'investigate'],
        'study': ['learn', 'examine', 'analyze', 'research', 'investigate'],
        'teach': ['instruct', 'educate', 'train', 'coach', 'mentor'],
        'discover': ['find', 'uncover', 'learn', 'realize', 'detect'],
        
        # Connection & networking
        'connect': ['link', 'join', 'network', 'engage', 'unite', 'attach', 'associate', 'relate'],
        'network': ['connect', 'socialize', 'build relationships', 'interact'],
        'join': ['connect', 'unite', 'combine', 'merge', 'link'],
        'link': ['connect', 'join', 'associate', 'relate', 'tie'],
        
        # Search & find
        'find': ['search', 'discover', 'locate', 'seek', 'uncover', 'identify', 'detect'],
        'search': ['explore', 'hunt', 'look', 'seek', 'find', 'query'],
        'look': ['search', 'seek', 'glance', 'peek'],
        
        # Quality adjectives
        'best': ['top', 'greatest', 'finest', 'excellent', 'outstanding', 'superior', 'premier', 'prime'],
        'top': ['best', 'highest', 'leading', 'foremost', 'premier'],
        'great': ['excellent', 'outstanding', 'remarkable', 'exceptional', 'superb'],
        'good': ['quality', 'solid', 'reliable', 'fine', 'decent'],
        'excellent': ['outstanding', 'superb', 'exceptional', 'first-rate', 'excellent'],
        
        # Time-related
        'new': ['recent', 'latest', 'fresh', 'modern', 'current', 'up-to-date', 'contemporary'],
        'recent': ['new', 'latest', 'recent', 'current', 'fresh'],
        'latest': ['most recent', 'newest', 'latest', 'current'],
        'old': ['ancient', 'former', 'previous', 'outdated', 'vintage'],
        'fast': ['quick', 'rapid', 'speedy', 'instant', 'swift', 'fleet', 'expeditious'],
        'quick': ['fast', 'rapid', 'speedy', 'swift', 'prompt'],
        'slow': ['gradual', 'leisurely', 'unhurried', 'sluggish'],
        
        # Size & scale
        'big': ['large', 'huge', 'major', 'significant', 'massive', 'enormous', 'gigantic'],
        'large': ['big', 'huge', 'major', 'substantial', 'considerable'],
        'small': ['little', 'tiny', 'minor', 'compact', 'modest', 'miniature'],
        'little': ['small', 'tiny', 'minor', 'slight'],
        
        # People & roles
        'people': ['users', 'profiles', 'members', 'person', 'human', 'individuals', 'folks'],
        'user': ['member', 'participant', 'individual', 'person', 'account'],
        'member': ['member', 'participant', 'subscriber', 'registered user'],
        'leader': ['executive', 'director', 'head', 'chief', 'boss'],
        'team': ['group', 'squad', 'crew', 'unit', 'organization'],
        
        # Events & meetings
        'event': ['meeting', 'gathering', 'conference', 'session', 'occasion', 'function', 'affair'],
        'meeting': ['gathering', 'assembly', 'session', 'conference', 'meeting'],
        'conference': ['convention', 'summit', 'forum', 'symposium'],
        'session': ['meeting', 'gathering', 'workshop', 'seminar'],
        'gathering': ['meeting', 'assembly', 'get-together', 'event'],
        
        # Solutions & answers
        'solution': ['answer', 'resolution', 'fix', 'approach', 'remedy', 'answer', 'result'],
        'answer': ['response', 'reply', 'solution', 'result'],
        'fix': ['repair', 'solve', 'resolve', 'correct', 'mend'],
        'resolve': ['solve', 'fix', 'settle', 'conclude'],
        
        # Projects & initiatives
        'project': ['initiative', 'endeavor', 'mission', 'program', 'undertaking', 'venture'],
        'initiative': ['project', 'effort', 'undertaking', 'enterprise'],
        'mission': ['objective', 'goal', 'purpose', 'assignment', 'task'],
        'program': ['project', 'initiative', 'plan', 'scheme'],
        
        # Skills & abilities
        'skill': ['ability', 'talent', 'expertise', 'competency', 'proficiency'],
        'ability': ['capability', 'skill', 'talent', 'competence'],
        'talent': ['gift', 'aptitude', 'skill', 'ability'],
        'expertise': ['knowledge', 'skill', 'mastery', 'proficiency'],
        
        # Business & work
        'job': ['position', 'role', 'employment', 'career', 'occupation'],
        'career': ['profession', 'vocation', 'occupation', 'career path'],
        'business': ['company', 'enterprise', 'organization', 'firm', 'corporation'],
        'company': ['business', 'organization', 'firm', 'enterprise'],
        
        # Education
        'education': ['learning', 'training', 'instruction', 'study', 'academics'],
        'school': ['institution', 'academy', 'university', 'college', 'institute'],
        'course': ['class', 'program', 'curriculum', 'module'],
        'training': ['education', 'instruction', 'coaching', 'development'],
        
        # Technology
        'tech': ['technology', 'IT', 'digital', 'software', 'computer'],
        'software': ['application', 'program', 'system', 'code'],
        'app': ['application', 'software', 'program', 'tool'],
        'tool': ['instrument', 'utility', 'application', 'resource'],
        'platform': ['system', 'framework', 'environment', 'infrastructure'],
        
        # Community
        'community': ['society', 'group', 'network', 'collective', 'circle'],
        'group': ['team', 'committee', 'task force', 'organization'],
        'network': ['system', 'web', 'connections', 'relationships'],
        
        # Impact & change
        'impact': ['effect', 'influence', 'result', 'outcome', 'consequence'],
        'change': ['transform', 'modify', 'alter', 'adapt', 'evolve'],
        'improve': ['enhance', 'upgrade', 'better', 'refine', 'optimize'],
        'grow': ['expand', 'increase', 'develop', 'evolve', 'progress'],
        
        # Leadership
        'lead': ['guide', 'direct', 'head', 'command', 'manage'],
        'manage': ['administer', 'oversee', 'direct', 'control', 'operate'],
        'organize': ['arrange', 'coordinate', 'plan', 'structure', 'systematize'],
        
        # Communication
        'talk': ['speak', 'converse', 'chat', 'discuss', 'communicate'],
        'speak': ['talk', 'address', 'present', 'communicate'],
        'chat': ['conversation', 'talk', 'discussion', 'dialogue'],
        'share': ['distribute', 'spread', 'communicate', 'exchange'],
        
        # Collaboration
        'collaborate': ['cooperate', 'work together', 'team up', 'partner'],
        'cooperate': ['collaborate', 'work together', 'join forces'],
        'partner': ['collaborate', 'ally', 'associate', 'join'],
        
        # Innovation
        'innovate': ['invent', 'create', 'pioneer', 'introduce', 'develop'],
        'invent': ['create', 'design', 'originate', 'conceive'],
        'pioneer': ['innovate', 'lead', 'initiate', 'start'],
        
        # Global & international
        'global': ['worldwide', 'international', 'world', 'universal'],
        'international': ['global', 'worldwide', 'multinational'],
        'worldwide': ['global', 'international', 'worldwide'],
        
        # Sector-specific
        'education': ['learning', 'teaching', 'instruction', 'academics', 'pedagogy'],
        'business': ['commerce', 'trade', 'industry', 'enterprise', 'commercial'],
        'health': ['wellness', 'medical', 'healthcare', 'fitness'],
        'technology': ['tech', 'IT', 'digital', 'computing', 'informatics'],
        'government': ['administration', 'authority', 'state', 'public sector'],
        'nonprofit': ['charity', 'NGO', 'non-governmental', 'not-for-profit'],
        'arts': ['creative', 'cultural', 'artistic', 'aesthetic'],
        'science': ['research', 'scientific', 'study', 'investigation'],
        
        # Common abbreviations & variations
        'info': ['information', 'data', 'details', 'facts'],
        'info': ['information', 'data', 'details'],
        'info': ['information', 'data'],
        'dept': ['department', 'division', 'unit'],
        'admin': ['administrator', 'management', 'supervisor'],
        'dir': ['director', 'head', 'chief'],
        'mgr': ['manager', 'supervisor', 'administrator'],
        'dev': ['development', 'developer', 'programmer'],
        'eng': ['engineer', 'engineering', 'technical'],
        'prod': ['product', 'production', 'manufacturing'],
        'mkt': ['marketing', 'market', 'promotion'],
        'sales': ['selling', 'business development', 'revenue'],
        'hr': ['human resources', 'personnel', 'people operations'],
        'it': ['information technology', 'tech', 'IT support'],
        'r&d': ['research and development', 'innovation', 'R&D'],
        'qa': ['quality assurance', 'testing', 'quality control'],
        'ui': ['user interface', 'design', 'UX'],
        'ux': ['user experience', 'usability', 'design'],
        'api': ['application programming interface', 'interface', 'endpoint'],
        'crm': ['customer relationship management', 'CRM system'],
        'erp': ['enterprise resource planning', 'ERP system'],
        
        # GCN-specific terms
        'council': ['board', 'committee', 'leadership', 'governance'],
        'chamber': ['association', 'society', 'organization', 'group'],
        'chapters': ['branches', 'locations', 'offices', 'sites'],
        'membership': ['subscription', 'enrollment', 'registration'],
        'initiative': ['project', 'program', 'effort', 'campaign'],
        'task force': ['committee', 'working group', 'team', 'panel'],
        'think tank': ['research group', 'institute', 'center', 'lab'],
        'roundtable': ['discussion', 'forum', 'dialogue', 'meeting'],
        'symposium': ['conference', 'summit', 'forum', 'convention'],
        'workshop': ['seminar', 'training', 'session', 'class'],
        'webinar': ['online seminar', 'virtual event', 'webcast'],
        'summit': ['conference', 'meeting', 'gathering', 'forum'],
        'forum': ['discussion', 'platform', 'board', 'community'],
        'hub': ['center', 'network', 'portal', 'gateway'],
        'portal': ['gateway', 'entrance', 'access point', 'hub'],
        'dashboard': ['panel', 'interface', 'control center'],
        'analytics': ['data', 'metrics', 'insights', 'analysis'],
        'metrics': ['measurements', 'KPIs', 'statistics', 'data'],
        'kpi': ['key performance indicator', 'metric', 'benchmark'],
        'benchmark': ['standard', 'reference', 'comparison', 'baseline'],
        
        # Common search terms
        'how to': ['guide', 'tutorial', 'instructions', 'steps'],
        'guide': ['manual', 'handbook', 'tutorial', 'instructions'],
        'tutorial': ['guide', 'lesson', 'instruction', 'walkthrough'],
        'steps': ['stages', 'phases', 'process', 'procedure'],
        'process': ['procedure', 'method', 'system', 'workflow'],
        'system': ['framework', 'structure', 'setup', 'infrastructure'],
        'framework': ['structure', 'system', 'model', 'foundation'],
        'model': ['example', 'template', 'pattern', 'prototype'],
        'template': ['example', 'sample', 'pattern', 'form'],
        'sample': ['example', 'instance', 'specimen', 'demo'],
        'example': ['sample', 'illustration', 'instance', 'demo'],
        
        # Emotions & states
        'happy': ['joyful', 'pleased', 'glad', 'content'],
        'sad': ['unhappy', 'depressed', 'down', 'sorrowful'],
        'angry': ['mad', 'furious', 'upset', 'irritated'],
        'calm': ['peaceful', 'relaxed', 'tranquil', 'serene'],
        
        # Colors (for filtering/searching)
        'red': ['crimson', 'scarlet', 'ruby', 'carmine'],
        'blue': ['azure', 'cobalt', 'navy', 'cerulean'],
        'green': ['emerald', 'jade', 'olive', 'lime'],
        'yellow': ['golden', 'amber', 'canary', 'lemon'],
        'black': ['dark', 'ebony', 'jet', 'onyx'],
        'white': ['pure', 'ivory', 'pearl', 'snow'],
        
        # Numbers & quantities
        'many': ['numerous', 'several', 'multiple', 'various', 'lots of'],
        'few': ['some', 'a couple', 'a handful', 'several'],
        'all': ['every', 'each', 'entire', 'total', 'complete'],
        'some': ['a few', 'several', 'a number of', 'certain'],
        'any': ['some', 'whatever', 'whichever', 'all'],
        
        # Time
        'today': ['now', 'currently', 'presently', 'this day'],
        'tomorrow': ['next day', 'future', 'coming day'],
        'yesterday': ['previous day', 'past', 'last day'],
        'now': ['currently', 'presently', 'immediately', 'at once'],
        'later': ['eventually', 'subsequently', 'afterward', 'future'],
        
        # Location
        'here': ['this place', 'this location', 'present location'],
        'there': ['that place', 'that location', 'elsewhere'],
        'everywhere': ['all over', 'throughout', 'in all places'],
        'near': ['close', 'adjacent', 'nearby', 'proximate'],
        'far': ['distant', 'remote', 'faraway', 'away'],
        
        # Common phrases
        'asap': ['as soon as possible', 'urgently', 'immediately', 'promptly'],
        'fyi': ['for your information', 'info', 'notification'],
        'tbd': ['to be determined', 'to be decided', 'pending'],
        'tba': ['to be announced', 'coming soon', 'upcoming'],
        'etc': ['and so on', 'and so forth', 'et cetera', 'additional'],
        'e.g.': ['for example', 'such as', 'like', 'including'],
        'i.e.': ['that is', 'namely', 'in other words', 'specifically'],
        
        # GCN platform specific
        'profile': ['account', 'page', 'identity', 'bio'],
        'feed': ['stream', 'timeline', 'updates', 'news'],
        'post': ['update', 'article', 'message', 'status'],
        'article': ['post', 'piece', 'write-up', 'content'],
        'content': ['material', 'information', 'data', 'substance'],
        'resource': ['asset', 'tool', 'material', 'source'],
        'library': ['collection', 'repository', 'archive', 'database'],
        'database': ['repository', 'archive', 'store', 'catalog'],
        'catalog': ['list', 'directory', 'inventory', 'registry'],
        'directory': ['list', 'catalog', 'index', 'register'],
        'index': ['list', 'catalog', 'directory', 'inventory'],
        
        # Actions on platform
        'login': ['sign in', 'authenticate', 'access', 'enter'],
        'logout': ['sign out', 'exit', 'leave', 'sign off'],
        'register': ['sign up', 'enroll', 'join', 'subscribe'],
        'subscribe': ['follow', 'join', 'sign up', 'enroll'],
        'follow': ['track', 'watch', 'subscribe', 'keep up with'],
        'like': ['favorite', 'upvote', 'appreciate', 'endorse'],
        'comment': ['respond', 'reply', 'react', 'feedback'],
        'share': ['distribute', 'repost', 'forward', 'spread'],
        'download': ['save', 'export', 'get', 'retrieve'],
        'upload': ['submit', 'add', 'post', 'send'],
        'edit': ['modify', 'change', 'update', 'revise'],
        'delete': ['remove', 'erase', 'cancel', 'eliminate'],
        'save': ['store', 'keep', 'preserve', 'bookmark'],
        'bookmark': ['save', 'favorite', 'keep', 'mark'],
        
        # Search-specific
        'filter': ['narrow', 'refine', 'sort', 'limit'],
        'sort': ['order', 'arrange', 'organize', 'rank'],
        'refine': ['improve', 'enhance', 'fine-tune', 'adjust'],
        'query': ['search', 'question', 'request', 'lookup'],
        'keyword': ['term', 'word', 'phrase', 'tag'],
        'tag': ['label', 'marker', 'category', 'keyword'],
        'category': ['class', 'type', 'group', 'classification'],
        'type': ['kind', 'sort', 'category', 'variety'],
        
        # Status & state
        'active': ['live', 'current', 'ongoing', 'running'],
        'inactive': ['inactive', 'paused', 'stopped', 'inactive'],
        'pending': ['awaiting', 'waiting', 'pending', 'to be done'],
        'approved': ['accepted', 'confirmed', 'authorized', 'validated'],
        'rejected': ['denied', 'declined', 'refused', 'dismissed'],
        'published': ['released', 'posted', 'live', 'public'],
        'draft': ['unpublished', 'incomplete', 'in progress', 'rough'],
        'complete': ['finished', 'done', 'concluded', 'ended'],
        'ongoing': ['active', 'current', 'in progress', 'continuing'],
        
        # Priority
        'urgent': ['critical', 'important', 'high priority', 'pressing'],
        'important': ['significant', 'crucial', 'key', 'vital'],
        'priority': ['precedence', 'importance', 'urgency'],
        'high': ['top', 'primary', 'main', 'principal'],
        'low': ['minor', 'secondary', 'lesser', 'subordinate'],
        
        # Difficulty
        'easy': ['simple', 'basic', 'straightforward', 'effortless'],
        'simple': ['easy', 'basic', 'plain', 'uncomplicated'],
        'hard': ['difficult', 'challenging', 'tough', 'complex'],
        'complex': ['complicated', 'intricate', 'sophisticated', 'advanced'],
        'advanced': ['expert', 'high-level', 'sophisticated', 'complex'],
        'beginner': ['novice', 'entry-level', 'starting', 'basic'],
        'intermediate': ['mid-level', 'average', 'moderate'],
        'expert': ['advanced', 'professional', 'skilled', 'master'],
        
        # Feedback & review
        'review': ['evaluate', 'assess', 'examine', 'inspect'],
        'rate': ['score', 'grade', 'evaluate', 'judge'],
        'evaluate': ['assess', 'appraise', 'judge', 'estimate'],
        'feedback': ['response', 'reaction', 'opinion', 'input'],
        'suggestion': ['recommendation', 'advice', 'proposal', 'idea'],
        'recommend': ['suggest', 'advise', 'propose', 'endorse'],
        
        # Relationship
        'friend': ['companion', 'ally', 'partner', 'associate'],
        'colleague': ['coworker', 'peer', 'associate', 'teammate'],
        'mentor': ['advisor', 'coach', 'guide', 'teacher'],
        'client': ['customer', 'patron', 'buyer', 'subscriber'],
        'customer': ['client', 'buyer', 'consumer', 'patron'],
        'partner': ['collaborator', 'ally', 'associate', 'teammate'],
        
        # Organization
        'department': ['division', 'unit', 'section', 'team'],
        'division': ['section', 'department', 'unit', 'branch'],
        'branch': ['office', 'location', 'site', 'outlet'],
        'office': ['location', 'workplace', 'site', 'branch'],
        'headquarters': ['main office', 'HQ', 'central office'],
        'regional': ['local', 'area', 'territorial', 'zone'],
        
        # Industry sectors (expanded)
        'sector': ['industry', 'field', 'domain', 'area'],
        'industry': ['sector', 'field', 'business', 'trade'],
        'field': ['area', 'domain', 'sector', 'discipline'],
        'domain': ['area', 'field', 'realm', 'sector'],
        
        # Education levels
        'degree': ['diploma', 'qualification', 'credential', 'certificate'],
        'certificate': ['certification', 'credential', 'qualification'],
        'diploma': ['degree', 'certificate', 'qualification'],
        'phd': ['doctorate', 'doctoral', 'PhD', 'Dr.'],
        'masters': ['MS', 'MA', "Master's", 'graduate degree'],
        'bachelors': ['BS', 'BA', "Bachelor's", 'undergraduate'],
        
        # Experience
        'experience': ['background', 'history', 'track record', 'expertise'],
        'background': ['history', 'experience', 'foundation'],
        'history': ['record', 'background', 'past', 'track record'],
        'track record': ['history', 'performance', 'record', 'achievements'],
        
        # Achievement
        'achievement': ['accomplishment', 'success', 'achievement', 'result'],
        'success': ['achievement', 'victory', 'triumph', 'accomplishment'],
        'award': ['prize', 'recognition', 'honor', 'accolade'],
        'recognition': ['acknowledgment', 'award', 'credit', 'praise'],
        'accomplishment': ['achievement', 'feat', 'success', 'attainment'],
        
        # Quality
        'quality': ['excellence', 'standard', 'caliber', 'grade'],
        'standard': ['norm', 'benchmark', 'criteria', 'level'],
        'excellence': ['superiority', 'outstanding', 'exceptional', 'quality'],
        'premium': ['high-quality', 'top-tier', 'superior', 'deluxe'],
        'professional': ['expert', 'skilled', 'qualified', 'experienced'],
        
        # Common verbs in search
        'want': ['desire', 'wish', 'need', 'require'],
        'need': ['require', 'want', 'must have', 'necessity'],
        'require': ['need', 'demand', 'necessitate', 'call for'],
        'prefer': ['choose', 'select', 'opt for', 'favor'],
        'choose': ['select', 'pick', 'opt for', 'decide on'],
        'select': ['choose', 'pick', 'opt for', 'elect'],
        
        # Location/place
        'place': ['location', 'spot', 'site', 'venue'],
        'location': ['place', 'position', 'site', 'venue'],
        'venue': ['location', 'place', 'site', 'facility'],
        'facility': ['building', 'premises', 'venue', 'location'],
        'office': ['workplace', 'location', 'site', 'branch'],
        'remote': ['distant', 'far', 'off-site', 'virtual'],
        'online': ['virtual', 'digital', 'internet-based', 'web-based'],
        'virtual': ['online', 'digital', 'remote', 'simulated'],
        
        # Schedule/time
        'schedule': ['calendar', 'timetable', 'agenda', 'plan'],
        'calendar': ['schedule', 'timetable', 'agenda'],
        'agenda': ['schedule', 'plan', 'program', 'itinerary'],
        'timeline': ['schedule', 'chronology', 'sequence', 'timetable'],
        'deadline': ['due date', 'target', 'cutoff', 'time limit'],
        'duration': ['length', 'period', 'timespan', 'extent'],
        'period': ['time', 'duration', 'interval', 'phase'],
        'session': ['meeting', 'class', 'period', 'interval'],
        
        # Payment & cost
        'cost': ['price', 'fee', 'charge', 'expense'],
        'price': ['cost', 'fee', 'charge', 'amount'],
        'fee': ['charge', 'cost', 'payment', 'rate'],
        'budget': ['fund', 'allowance', 'allocation', 'resources'],
        'free': ['complimentary', 'no cost', 'gratis', 'without charge'],
        'pay': ['compensate', 'remunerate', 'compensate', 'shell out'],
        'affordable': ['inexpensive', 'budget-friendly', 'reasonably priced'],
        
        # Size & scope
        'size': ['dimension', 'scale', 'magnitude', 'extent'],
        'scale': ['size', 'scope', 'range', 'extent'],
        'scope': ['range', 'extent', 'breadth', 'coverage'],
        'range': ['variety', 'selection', 'assortment', 'array'],
        'variety': ['assortment', 'selection', 'range', 'diversity'],
        'diversity': ['variety', 'range', 'assortment', 'mix'],
        
        # Level
        'level': ['stage', 'phase', 'degree', 'extent'],
        'stage': ['phase', 'stage', 'level', 'point'],
        'phase': ['stage', 'phase', 'period', 'step'],
        'step': ['stage', 'phase', 'level', 'step'],
        
        # Group/collection
        'group': ['team', 'collection', 'set', 'assembly'],
        'collection': ['assortment', 'compilation', 'set', 'group'],
        'set': ['group', 'collection', 'assortment', 'bunch'],
        'list': ['catalog', 'directory', 'inventory', 'register'],
        'catalog': ['list', 'directory', 'inventory', 'index'],
        
        # Status indicators
        'available': ['accessible', 'obtainable', 'ready', 'free'],
        'unavailable': ['not available', 'out of stock', 'unobtainable'],
        'open': ['available', 'accessible', 'unlocked', 'free'],
        'closed': ['shut', 'locked', 'unavailable', 'inaccessible'],
        'full': ['complete', 'entire', 'whole', 'filled'],
        'empty': ['vacant', 'unfilled', 'void', 'blank'],
        'complete': ['full', 'entire', 'whole', 'total'],
        'partial': ['incomplete', 'partial', 'fragmentary', 'unfinished'],
        
        # Common prefixes/suffixes handled by n-grams
        # But we add some common word variations
        'organization': ['organisation', 'org', 'group', 'entity'],
        'organize': ['organise', 'arrange', 'coordinate', 'plan'],
        'realize': ['realise', 'understand', 'recognize', 'become aware'],
        'prioritize': ['prioritise', 'rank', 'order', 'prefer'],
        'standardize': ['standardise', 'normalize', 'regularize'],
    }
    
    @classmethod
    def expand(cls, query: str, language: str = 'en') -> List[str]:
        """
        Expand query with synonyms.
        
        Args:
            query: Original search query
            language: Language code (currently only 'en' supported)
            
        Returns:
            List of expanded terms including original
        """
        if language != 'en':
            return [query]
        
        terms = query.lower().split()
        expanded = set(terms)
        
        for term in terms:
            if term in cls.SYNONYMS:
                expanded.update(cls.SYNONYMS[term])
        
        return list(expanded)
    
    @classmethod
    def get_synonyms_for_term(cls, term: str) -> List[str]:
        """Get all synonyms for a specific term"""
        return cls.SYNONYMS.get(term.lower(), [])
    
    @classmethod
    def add_synonym(cls, term: str, synonyms: List[str]):
        """Add new synonym mapping (for dynamic updates)"""
        cls.SYNONYMS[term.lower()] = [s.lower() for s in synonyms]
