"""Additions and taxonomy changes on top of data_live.json (the original Atlas master).

Each new company row: [name, layer, hq, isUS, latest round/event, valuation, investors, description,
status, website, stage] plus sources [(title, url)] and tags.
"""

# old layer -> new layer for whole layers that keep their meaning
LAYER_MAP = {'compute': 'compute', 'data': 'data', 'devtools': 'devtools', 'sim': 'sim', 'eval': 'eval',
             'brain': 'brain', 'mw': 'mw', 'humanoid': 'humanoid', 'vertical': 'vertical', 'bigtech': 'bigtech'}

# per-company reclassification (old 'comp' layer is split; research bodies get their own layer)
RECLASS = {
    'Westmag': 'motion', 'Anvil Robotics': 'motion',
    'Psyonic': 'hands', 'Proception': 'hands', 'Mimic': 'hands', 'Tangent Robotics': 'hands',
    'GelSight': 'sensing', 'Ouster': 'sensing',
    'AgileX Robotics': 'industrial',
    'Ant Group (Robbyant)': 'bigtech',
    'Inria (Pinocchio · HUCEBOT)': 'research', 'A*STAR (National Robotics Programme)': 'research',
    'Singapore Embodied AI Challenge': 'research', 'TeleAI (China Telecom AI Institute)': 'research',
    'Mila (Quebec AI Institute)': 'research', 'LawZero (Yoshua Bengio)': 'research',
}

# extra investors appended to existing rows (from sources cited on the new rows)
EXTRA_INVESTORS = {
    'Apptronik': 'XMAQUINA',
}

TAGS = {
    'PrismaX': ['crypto'], 'OpenMind': ['crypto'], 'Mecka AI': ['crypto-backed'], 'Axis Robotics': ['crypto-backed'],
    'Zipline': ['crypto-backed'], 'NEURA Robotics': ['crypto-backed'], 'BitRobot (FrodoBots Lab)': ['crypto'],
    'peaq': ['crypto'], 'XMAQUINA': ['crypto'], 'Apptronik': ['crypto-backed'],
}

NEW = [
 # ---------------- materials ----------------
 dict(row=['MP Materials', 'materials', 'Las Vegas, NV', 1, 'NYSE: MP · Q3 2026 revenue $148M (+176%); GM magnet deliveries start Q4 2026', 'Public',
           'US Department of Defense (2025 partnership)',
           'The only scaled US rare-earth miner (Mountain Pass) and NdFeB magnet maker (Independence plant, Fort Worth). GM magnet qualification complete; long-term Apple supply agreement in development; a larger "10X" magnet plant planned. NdPr oxide output +41% year on year (Q3 2026)',
           'p', 'mpmaterials.com', 'public'],
      src=[('24/7 Wall St. — MP Materials Q3 2026 results (2026-11-05)', 'https://247wallst.com/cards/mp-materials-q3-2026-earnings-mp-01m6pw5rybxy1nbkfz55feqnyy'),
           ('MP Materials — Q2 2026 results', 'https://investors.mpmaterials.com/investor-news/news-details/2026/MP-Materials-Reports-Second-Quarter-2026-Results/default.aspx')]),
 dict(row=['Vulcan Elements', 'materials', 'Research Triangle, NC', 1, '$65M Series A · Aug 2025; conditional $620M DoD loan and $50M Commerce Department equity · Nov 2025', '—',
           'US Department of Commerce (equity stake); US Department of Defense (loan)',
           'US NdFeB magnet maker for defense and commercial customers; with ReElement targets up to 10,000 t of magnet material over several years; supplying the US Army drone push (Sep 2026)',
           'c', 'vulcanelements.com', 'early'],
      src=[('Mining.com — Pentagon lends $700M to Vulcan and ReElement for magnets', 'https://www.mining.com/web/pentagon-lends-700-million-to-vulcan-reelement-for-magnets/'),
           ('Defense News — Vulcan Elements wins Pentagon deals as $65M round fuels expansion (2025-08-25)', 'https://www.defensenews.com/industry/2025/08/25/vulcan-elements-wins-pentagon-deals-as-65m-round-fuels-expansion/'),
           ('Axios — Vulcan supplying rare-earth magnets for Army drone push (2026-09-23)', 'https://axios.com/2026/09/23/vulcan-magnets-army-drones-skyfoundry')]),
 dict(row=['Niron Magnetics', 'materials', 'Minnesota', 1, '$150M loan from the Shakopee Mdewakanton Sioux Community · Aug 2026; conditional $150M Department of War commitment', '—',
           'Shakopee Mdewakanton Sioux Community (investor since 2016), Honda',
           'Rare-earth-free iron-nitride permanent magnets. Sartell, MN plant starts production in 2027; a second US plant of ~10,000 t/yr is planned, construction from 2028',
           'c', 'nironmagnetics.com', 'undisc'],
      src=[('Mining Weekly — Niron secures $150M loan for first plant (2026-08-19)', 'https://www.miningweekly.com/article/rare-earth-free-magnet-maker-niron-secures-150m-loan-for-first-plant-2026-08-19'),
           ('Niron Magnetics — conditional $150M Department of War commitment', 'https://nironmagnetics.com/niron-magnetics-receives-conditional-150-million-department-of-war-commitment/'),
           ('Niron Magnetics — investment from Honda Motor', 'https://nironmagnetics.com/niron-magnetics-secures-investment-from-honda-motor-co-ltd/')]),
 dict(row=['JL Mag Rare-Earth (金力永磁)', 'materials', 'Ganzhou, China', 0, 'Listed Shenzhen 300748 and HKEX 6680', 'Public', '—',
           'One of the largest high-performance NdFeB magnet makers, supplying EV motors and robot actuators. China produces about 90% of NdFeB magnets. For comparison only',
           'p', 'jlmag.com.cn', 'public'],
      src=[('JL Mag — company site', 'https://www.jlmag.com.cn/')]),
 # ---------------- motion ----------------
 dict(row=['Harmonic Drive Systems', 'motion', 'Tokyo, Japan', 0, 'Listed Tokyo 6324', 'Public', '—',
           'Inventor and reference supplier of strain-wave (harmonic) gear reducers, the standard precision reducer in robot and humanoid joints. For comparison only',
           'p', 'hds.co.jp', 'public'],
      src=[('Harmonic Drive Systems — company site', 'https://www.hds.co.jp/english/'),
           ('Investing.com — Harmonic Drive surges on humanoid order outlook', 'https://www.investing.com/news/stock-market-news/this-japanese-stock-is-surging-on-positive-outlook-for-humanoid-robot-orders-4367329')]),
 dict(row=['Leaderdrive (绿的谐波)', 'motion', 'Suzhou, China', 0, 'STAR Market 688017 · 2025 revenue CNY 571M (+47%), net profit CNY 124M', 'Public', '—',
           'Largest Chinese harmonic-reducer maker, 30–40% of China\'s market (J.P. Morgan); customers include AgiBot and UBTech. For comparison only',
           'p', 'leaderdrive.com', 'public'],
      src=[('Humanoid Guide — Leaderdrive reducers surge as humanoid demand lifts shares', 'https://humanoid.guide/leaderdrive-harmonic-reducers-surge-as-humanoid-demand-lifts-shares/')]),
 dict(row=['Nabtesco', 'motion', 'Tokyo, Japan', 0, 'Listed Tokyo 6268', 'Public', '—',
           'Leading maker of RV (cycloidal) precision reducers used in the heavy joints of industrial robots. For comparison only',
           'p', 'nabtesco.com', 'public'],
      src=[('Nabtesco — precision reduction gears', 'https://www.nabtesco.com/en/')]),
 dict(row=['Schaeffler', 'motion', 'Herzogenaurach, Germany', 0, 'Listed Frankfurt · Humanoid actuator and deployment deal · May 2026', 'Public', '—',
           'Bearing and drivetrain maker turning into a humanoid-actuator supplier: preferred actuator supplier to Humanoid (over half of its joint-actuator demand for wheeled platforms through 2031; a seven-digit actuator volume over five years) and investor in NEURA; deploying humanoids in its own plants from Dec 2026. For comparison only',
           'p', 'schaeffler.com', 'public'],
      src=[('Robotics Tomorrow — Humanoid signs landmark deal with Schaeffler (2026-05-13)', 'https://www.roboticstomorrow.com/news/2026/05/13/humanoid-secures-landmark-deal-with-schaeffler-to-deploy-thousands-of-humanoid-robots/26562/')]),
 # ---------------- sensing ----------------
 dict(row=['Hesai Group', 'sensing', 'Shanghai, China', 0, 'NASDAQ: HSAI · Q3 2026 revenue CNY 1.07B (+34%)', 'Public', '—',
           'Largest lidar maker by volume. Robotics-related businesses (robot lidar, 3D spatial data, robot joint modules) were over half of Q3 2026 revenue; 729,673 lidars and 23,405 robot actuation modules shipped in the quarter. For comparison only',
           'p', 'hesaitech.com', 'public'],
      src=[('KrASIA — Robotics over half of Hesai\'s Q3 2026 revenue (2026-11-17)', 'https://kr-asia.com/robotics-related-businesses-account-for-over-half-of-hesais-q3-2026-revenue')]),
 dict(row=['RealSense', 'sensing', 'Cupertino, CA', 1, '$50M Series A · Jul 2025 (Intel spin-out); dormakaba minority investment · Nov 2025', '—',
           'Intel Capital, MediaTek Innovation Fund, dormakaba',
           'Depth cameras spun out of Intel; claims use in 60% of AMRs and humanoids worldwide (company claim). D585 Pro AI depth camera (2026), NVIDIA collaboration; RealSenseID biometrics spun off with up to $19M',
           'c', 'realsenseai.com', 'early'],
      src=[("Tom's Hardware — RealSense completes spin-out, $50M from Intel Capital and MediaTek (2025-07)", 'https://www.tomshardware.com/tech-industry/realsense-completes-spin-out-from-intel-gets-usd50-million-in-funding-from-intel-capital-and-mediatek'),
           ('Business Wire — RealSense spin-out, NVIDIA collaboration', 'https://www.businesswire.com/news/home/20251008178223/en/RealSense-Spins-Out-from-Intel-Secures-%2450-Million-and-Announces-Strategic-Collaboration-With-NVIDIA-to-Accelerate-Physical-AI-and-Robotics')]),
 dict(row=['Orbbec (奥比中光)', 'sensing', 'Shenzhen, China', 0, 'STAR Market 688322', 'Public', '—',
           '3D vision and depth sensors; a main depth-camera supplier to Chinese robot makers. For comparison only',
           'p', 'orbbec.com', 'public'],
      src=[('Orbbec — company site', 'https://www.orbbec.com/')]),
 # ---------------- hands ----------------
 dict(row=['Sharpa', 'hands', 'Singapore', 0, 'Funding undisclosed; press calls it a unicorn (unverified)', '—', '—',
           'SharpaWave hand: 22 active DoF, ~1,000 tactile sensors per fingertip, reportedly ~$50k; North humanoid; D01 robot, W02 hand and AE01 data glove (IROS 2026); hands in NVIDIA\'s GR00T humanoid reference design. Founders reportedly from Hesai (unconfirmed)',
           'u', 'sharpa.com', 'undisc'],
      src=[('KrASIA — Sharpa surfaces as robotics venture linked to Hesai founders (2026-01-30)', 'https://kr-asia.com/singapore-based-sharpa-surfaces-as-robotics-venture-linked-to-hesai-founders'),
           ('The AI Insider — Sharpa and NVIDIA collaborate on dexterous training (2026-03-16)', 'https://theaiinsider.tech/2026/03/16/ai-robotics-unicorn-sharpa-and-nvidia-collaborating-for-dexterous-robot-training')]),
 dict(row=['Inspire Robots (因时机器人)', 'hands', 'Beijing, China (unverified)', 0, 'Series C1 + C2, several hundred million CNY · Apr 2026', '—',
           'China Mobile Chain Leader Fund, Shenzhen Capital Group, Beijing AI Industry Investment Fund',
           'Dexterous hands and micro linear actuators; over 10,000 hands shipped in 2025, widely used by Chinese humanoid makers. For comparison only',
           'c', 'inspire-robots.com', 'late'],
      src=[('36Kr Japan — Inspire Robots raises Series C, 10,000+ hands shipped in 2025 (2026-04-09)', 'https://36kr.jp/487971/')]),
 # ---------------- contract manufacturing ----------------
 dict(row=['Jabil', 'mfg', 'St. Petersburg, FL', 1, 'NYSE: JBL · Apptronik manufacturing partnership · Feb 2025', 'Public', '—',
           'Contract manufacturer building Apptronik\'s Apollo humanoids and piloting them in its own factories',
           'p', 'jabil.com', 'public'],
      src=[('Business Wire — Apptronik and Jabil collaborate to scale Apollo production (2025-02-25)', 'https://www.businesswire.com/news/home/20250225753929/en/Apptronik-and-Jabil-Collaborate-to-Scale-Production-of-Apollo-Humanoid-Robots-and-Deploy-in-Manufacturing-Operations')]),
 dict(row=['Foxconn (Hon Hai)', 'mfg', 'New Taipei, Taiwan', 0, 'TWSE: 2317 · PIPE investor in Agility Robotics de-SPAC (Nov 2026)', 'Public', '—',
           'Largest electronics contract manufacturer; investor in Agility Robotics and a robot manufacturing partner. For comparison only',
           'p', 'foxconn.com', 'public'],
      src=[('Agility Robotics row in this Atlas (de-SPAC, Foxconn PIPE)', 'https://www.agilityrobotics.com/')]),
 # ---------------- industrial arms and cobots ----------------
 dict(row=['FANUC', 'industrial', 'Yamanashi, Japan', 0, 'Tokyo 6954 · H1 FY2026 sales JPY 474B (+16%), net income +41%; FY forecast JPY 1.01T', 'Public', '—',
           'Largest industrial-robot and CNC maker; names AI data centres, semiconductors and humanoid-robot components among China demand drivers. For comparison only',
           'p', 'fanuc.co.jp', 'public'],
      src=[('AJ Bell / Alliance News — Fanuc raises outlook after first-half profit jump (2026-10-23)', 'https://www.ajbell.co.uk/news/articles/fanuc-raises-outlook-record-highs-following-first-half-profit-jump')]),
 dict(row=['ABB Robotics', 'industrial', 'Zurich, Switzerland', 0, 'SoftBank Group acquiring for $5.4B (announced Oct 2025)', '—', '—',
           'One of the two largest industrial-robot makers; becoming SoftBank\'s physical-AI hardware base. For comparison only',
           'x', 'abb.com/robotics', 'acq'],
      src=[('TechCrunch — SoftBank buys ABB\'s robotics unit (2025-10-08)', 'https://techcrunch.com/2025/10/08/softbank-bulks-up-its-robotics-portfolio-with-abb-groups-robotics-unit')]),
 dict(row=['Yaskawa Electric', 'industrial', 'Kitakyushu, Japan', 0, 'Listed Tokyo 6506', 'Public', '—',
           'Motoman industrial robots, servo motors and drives. For comparison only', 'p', 'yaskawa-global.com', 'public'],
      src=[('Yaskawa — company site', 'https://www.yaskawa-global.com/')]),
 dict(row=['KUKA', 'industrial', 'Augsburg, Germany', 0, 'Owned by Midea Group since 2017', '—', '—',
           'Industrial robots and automation; Chinese-owned European incumbent. For comparison only', 'x', 'kuka.com', 'acq'],
      src=[('KUKA — company site', 'https://www.kuka.com/')]),
 dict(row=['Universal Robots (Teradyne Robotics)', 'industrial', 'Odense, Denmark', 0, 'Teradyne Robotics Q2 2026 revenue $100M (+33%)', '—', '—',
           'Leading cobot maker; with MiR mobile robots forms Teradyne Robotics (8% of Teradyne revenue). For comparison only', 'x', 'universal-robots.com', 'acq'],
      src=[('The Robot Report — Teradyne Robotics revenue rises 33% in Q2 2026 (2026-07-30)', 'https://www.therobotreport.com/teradyne-robotics-revenue-rises-33-year-over-year-in-q2/')]),
 dict(row=['Estun Automation (埃斯顿)', 'industrial', 'Nanjing, China', 0, 'Listed Shenzhen 002747', 'Public', '—',
           'Leading Chinese industrial-robot maker; Chinese brands are gaining share at home and exporting (IFR, Sep 2026). For comparison only',
           'p', 'estun.com', 'public'],
      src=[('IFR — Exciting times for robot suppliers (2026-09-28)', 'https://ifr.org/post/exciting-times-for-robot-suppliers')]),
 dict(row=['Aitu Zhiyuan Embodied Intelligence (艾图智元)', 'industrial', 'Hangzhou, China', 0, 'Joint venture registered · Jun 2026 (no external round disclosed)', '—',
           'AgiBot, Jack Technology',
           'AgiBot and Jack Technology joint venture for embodied-AI and industrial robots; registered business scope covers R&D, manufacture and sale of intelligent and industrial robots. Shareholders are 智元创新（上海）科技股份有限公司 and 艾图（浙江）智能缝制科技有限公司 (a Jack Technology unit, SSE 603337); legal representative 张瀚文',
           'c', '—', 'undisc'],
      src=[('Securities Daily via Sina Finance — 艾图智元具身智能科技（杭州）有限公司成立 (2026-06-08)', 'https://finance.sina.com.cn/jjxw/2026-06-08/doc-iniasscn8707654.shtml'),
           ('Huxiu — 智元机器人、杰克科技成立具身智能科技公司 (2026-06-08)', 'https://www.huxiu.com/moment/1252425.html')]),
 dict(row=['Kling AI (可灵)', 'sim', 'Beijing, China', 0, 'Outside round ~RMB 19.8B (~$2.9B) for 16.67% · announced Jul 2026, completed Oct 2026; Hong Kong IPO reported as early as 2027 (not filed)', '~$18B post-money',
           'CPE Yuanfeng (lead), Guofang Venture Capital (lead), BlueFive (lead), Tencent (lead), Zhongguancun Science City Fund (lead), CITIC Securities (lead), Alibaba Cloud, Baidu, Huace Film & TV, Houwei Capital (Mango), China Internet Investment Fund',
           'Kuaishou\'s video-generation model business (Beijing Kling), still controlled and consolidated by Kuaishou (1024.HK). Kling 4.0 released Sep–Oct 2026; annualised revenue run rate about $500M in Mar 2026; Q2 2026 revenue above RMB 850M',
           'c', 'klingai.com', 'late'],
      src=[('BigGo Finance — Kling AI funding at $18B valuation (2026-07-02)', 'https://finance.biggo.com/news/ec6ddb2d-dfc5-4712-8355-3249156bf040'),
           ('QuantLogix — Kling AI IPO brief (2026-12-06)', 'https://quantlogix.ai/quantlogix-ipo-brief-kling-2026-12-06'),
           ('Crypto Briefing — Kling 4.0 ahead of Hong Kong listing (2026-09-28)', 'https://cryptobriefing.com/kuaishou-kling-ai-video-model-hong-kong-ipo/')]),
 # ---------------- humanoid ----------------
 dict(row=['PokeBot', 'humanoid', 'China', 0, 'Pre-A, "hundreds of millions of dollars" (TechNode, Caixin; Caproasia says ~$100M) · Aug 2026; angel round tens of millions of dollars · Apr 2026', '—',
           'Shunwei Capital (lead), Matrix Partners (lead), Yunqi Partners, Xiaomi Strategic Investment, Highlight Capital, BV Baidu Ventures, Ubiquant Ventures, Junshan Capital, SEE Fund, Liepin Investment, Yuannuo Capital, ETC Capital, InnoAngel Fund, Oriental Fortune',
           'General-purpose household robots (cooking, clothes folding) built on a world action model, real-world reinforcement learning and in-house data-collection hardware; founded Apr 2026 by Xu Huazhe',
           'c', '—', 'early'],
      src=[('TechNode — PokeBot raises hundreds of millions of dollars in pre-A funding (2026-08-06)', 'https://technode.com/2026/08/06/pokebot-raises-hundreds-of-millions-of-dollars-in-pre-a-funding/'),
           ('Caixin Global — PokeBot raises hundreds of millions of dollars (2026-08-05)', 'https://www.caixinglobal.com/2026-08-05/chinese-robotics-startup-pokebot-raises-hundreds-of-millions-of-dollars-102471583.html'),
           ('Gasgoo — PokeBot raises another nine-figure round (2026-08-03)', 'https://autonews.gasgoo.com/articles/news/seeds-making-robots-cook-mapo-tofu-pokebot-raises-another-nine-figure-round-2084294293345771521')]),
 dict(row=['NEURA Robotics', 'humanoid', 'Metzingen, Germany', 0, 'Series C up to $1.4B · Jun 2026 (Tether lead)', '~$7B (Bloomberg)',
           'Tether (lead), Qualcomm, Amazon, NVIDIA, Bosch, Schaeffler, European Investment Bank, imec.xpand, Lingotto Horizon, InterAlpen Partners, XMAQUINA',
           'German cognitive-robot and humanoid maker; Neuraverse platform and NEURA Gyms real-world training sites; order backlog above $1B (company). For comparison only',
           'c', 'neura-robotics.com', 'late'],
      src=[('The Next Web — NEURA raises up to $1.4B, Tether leads (2026-06-10)', 'https://thenextweb.com/news/neura-robotics-1-4b-series-c-physical-ai')]),
 dict(row=['LimX Dynamics (逐际动力)', 'humanoid', 'Shenzhen, China', 0, 'Pre-IPO ~$200M · Jul 2026 at CNY 15B (~$2.21B); $200M Series B · Feb 2026; ~$400M raised in six months; Hong Kong IPO in confidential review (TNW)', '~$2.21B (CNY 15B, Jul 2026)',
           'IDG Capital (lead), Lens Technology (lead), Stone Venture (lead), GGG Group, Redstone VC, WestSummit Capital, Hefei Binhu Industry Development Group, NIO Capital, JD, Oriental Fortune Capital, CoStone Capital, Shangqi Capital, Future Capital',
           'Humanoid and legged-robot maker founded 2022 by Will Zhang (former Ohio State professor): Oli general-purpose humanoid, Luna interactive humanoid, TRON 1 / TRON 2 legged platforms, COSA agentic robot OS, open-source FluxVLA engine. More than half of orders come from outside China; Middle East deployment push',
           'c', 'limxdynamics.com', 'late'],
      src=[('LimX Dynamics — closes US$200M Pre-IPO round (2026-07-14)', 'https://www.limxdynamics.com/ja/news/BK000064'),
           ('The Next Web — LimX raises $200M at $2.2B as the humanoid IPO race heats up (2026-07-14)', 'https://thenextweb.com/news/limx-dynamics-2-2-billion-humanoid-pre-ipo'),
           ('The Robot Report — LimX Dynamics raises $200M for humanoid expansion (2026-02-04)', 'https://www.therobotreport.com/limx-dynamics-raises-200m-for-humanoid-robot-expansion/')]),
 # ---------------- crypto and decentralised robotics ----------------
 dict(row=['BitRobot (FrodoBots Lab)', 'crypto', 'Singapore', 0, '$6M seed · Feb 2025 ($8M raised in total)', '—',
           'Protocol VC (lead), Big Brain Holdings, Fabric Ventures, Zee Prime Capital, Tioga Capital, Sfermion, Solana Ventures, Virtuals Protocol',
           'Crypto-incentivised network of subnets for embodied-AI data collection and research on Solana, co-developed with Protocol Labs',
           'c', 'bitrobot.ai', 'seed'],
      src=[('Chainwire — FrodoBots Lab raises $8M to launch BitRobot (2025-02-13)', 'https://chainwire.org/2025/02/13/frodobots-lab-raises-8m-to-launch-bitrobot-a-crypto-network-of-subnets-for-embodied-ai-research/')]),
 dict(row=['peaq', 'crypto', 'Unverified', 0, '$15M pre-launch round (2024, per The Block); Doosan Robotics cobot on peaqOS Pro · Sep 2026', '—', '—',
           'DePIN network for machines: on-chain identity, wallet and verifiable performance records so robots can transact and earn; settles on Solana',
           'u', 'peaq.xyz', 'undisc'],
      src=[('Solana Compass — Doosan Robotics and peaq partner on physical AI (2026-09-17)', 'https://solanacompass.com/news/doosan-robotics-and-peaq-partner-on-physical-ai-bringing-industrial-cobots'),
           ('The Block — peaq raises $15M in pre-launch funding', 'https://www.theblock.co/amp/post/285001/depin-layer-1-peaq-raises-15-million-in-pre-launch-funding')]),
 dict(row=['XMAQUINA', 'crypto', 'Spain', 0, '>$10M via on-chain Genesis Auction (from Jan 2025)', '—',
           'Borderless Capital, Moonrock Capital, MH Ventures, CoinIX; ~2,000 contributors',
           'DAO that takes minority stakes in robotics companies (holds Apptronik; approved an allocation in NEURA); token DEUS; launched an on-chain market for pre-IPO humanoid equity',
           'c', 'xmaquina.io', 'seed'],
      src=[('The AI Insider — Spain-based DAO XMAQUINA raises $10M (2026-01-15)', 'https://theaiinsider.tech/2026/01/15/spain-based-dao-xmaquina-raises-10m-for-early-stage-robotics-investments/')]),
]

INVESTOR_NOTES = {
    'Paradigm': ('Crypto-native VC co-founded by Matt Huang and Fred Ehrsam. Fund IV, $1.2B (8 Jul 2026), covers crypto, AI and robotics; non-crypto bets include Zipline, SendCutSend and True Anomaly. Co-founded the Tempo stablecoin chain with Stripe.',
                 'https://www.theblock.co/post/407617/paradigm-raises-1-2-billion-fourth-fund-crypto-ai-robotics'),
    'Tether': ('Stablecoin issuer; led NEURA Robotics\' Series C of up to $1.4B (Jun 2026).', 'https://thenextweb.com/news/neura-robotics-1-4b-series-c-physical-ai'),
    'Pantera': ('Crypto fund; led OpenMind\'s $20M round for a decentralised robot OS (Aug 2025).', 'https://www.theblock.co/amp/post/365312/pantera-leads-20-million-raise-for-openminds-decentralized-operating-system-for-robots'),
    'Framework Ventures': ('Crypto-native fund; led Mecka AI\'s $60M Series A (Jun 2026).', ''),
    'Protocol VC': ('Crypto VC; led FrodoBots Lab\'s $6M seed for BitRobot (Feb 2025).', 'https://chainwire.org/2025/02/13/frodobots-lab-raises-8m-to-launch-bitrobot-a-crypto-network-of-subnets-for-embodied-ai-research/'),
    'Inovia Capital': ('Runs the Mila–Inovia Venture Scientist Fund (target $100M, ~55 AI-native companies, Jan 2026), which can invest before a company is incorporated.', 'https://mila.quebec/en/news/mila-and-inovia-capital-are-partnering-to-launch-the-venture-scientist-fund-propelling-canadas'),
    'SoftBank': ('Buying ABB Robotics for $5.4B (announced Oct 2025); led Skild AI at >$14B (Jan 2026).', 'https://techcrunch.com/2025/10/08/softbank-bulks-up-its-robotics-portfolio-with-abb-groups-robotics-unit'),
}

EXTRA_CORP = [
    ('ABB Robotics', 'SoftBank', 'acquired', 'SoftBank Group acquiring for $5.4B (announced Oct 2025)'),
    ('KUKA', 'Midea Group', 'parent', 'Owned by Midea since 2017'),
    ('Universal Robots (Teradyne Robotics)', 'Teradyne', 'parent', 'Part of Teradyne Robotics'),
    ('Agility Robotics', 'Foxconn (Hon Hai)', 'stake', 'Foxconn PIPE in the de-SPAC'),
    ('Apptronik', 'Jabil', 'partner', 'Jabil manufactures Apollo (Feb 2025)'),
    ('Humanoid', 'Schaeffler', 'partner', 'Schaeffler: preferred actuator supplier and deployment partner (May 2026)'),
]

# sources for rows added to the master on 6 Dec 2026 whose links sit only in the global source list
ATTACH = {
    'Mila (Quebec AI Institute)': ['Mila —'],
    'LawZero (Yoshua Bengio)': ['LawZero', 'Yoshua Bengio — personal site'],
    'Horizon Robotics (地平线)': ['Horizon Robotics', '地平线'],
    'XPENG Robotics (IRON)': ['XPENG Robotics', '小鹏'],
}

# Source check, per company. V = primary source or two independent sources opened;
# S = one secondary source opened; C = company statement only; B = basic listing facts only
# (exchange, ticker, business line) linked to the company site; U = unverified.
# Companies not listed here are marked A = not yet re-audited in the Dec 2026 pass.
VERIFY = {
    'MP Materials': 'S', 'Vulcan Elements': 'S', 'Niron Magnetics': 'S', 'JL Mag Rare-Earth (金力永磁)': 'B',
    'Harmonic Drive Systems': 'B', 'Leaderdrive (绿的谐波)': 'S', 'Nabtesco': 'B', 'Schaeffler': 'S',
    'Hesai Group': 'S', 'RealSense': 'V', 'Orbbec (奥比中光)': 'B', 'Sharpa': 'U', 'Inspire Robots (因时机器人)': 'S',
    'Jabil': 'B', 'Foxconn (Hon Hai)': 'B', 'FANUC': 'S', 'ABB Robotics': 'S', 'Yaskawa Electric': 'B', 'KUKA': 'B',
    'Universal Robots (Teradyne Robotics)': 'S', 'Estun Automation (埃斯顿)': 'B', 'Aitu Zhiyuan Embodied Intelligence (艾图智元)': 'V', 'Kling AI (可灵)': 'S', 'PokeBot': 'V', 'NEURA Robotics': 'S', 'LimX Dynamics (逐际动力)': 'V',
    'BitRobot (FrodoBots Lab)': 'C', 'peaq': 'U', 'XMAQUINA': 'S',
    'Mila (Quebec AI Institute)': 'V', 'LawZero (Yoshua Bengio)': 'C', 'Horizon Robotics (地平线)': 'V', 'XPENG Robotics (IRON)': 'V',
}
VERIFY_LABEL = {'V': 'Verified: primary source or two independent sources', 'S': 'Single secondary source',
                'C': 'Company statement only', 'B': 'Basic listing facts only', 'U': 'Unverified',
                'A': 'Not yet re-audited (Dec 2026 pass in progress)'}

# Standard categories: ISO 8373:2021 / IFR World Robotics for robot makers, a standard
# robot bill-of-materials breakdown for the supply chain, and plain sector labels elsewhere.
STD_LAYER = {
    'industrial': 'ISO 8373 / IFR: industrial robot',
    'humanoid': 'ISO 8373 / IFR: service robot (humanoid, general purpose)',
    'vertical': 'ISO 8373 / IFR: professional service robot',
    'materials': 'Robot BOM: materials (magnets, rare earths)',
    'motion': 'Robot BOM: actuation (reducers, motors, screws, bearings, joint modules)',
    'sensing': 'Robot BOM: sensors (vision, lidar, force/torque, tactile)',
    'hands': 'Robot BOM: end effectors (hands, grippers)',
    'mfg': 'Robot BOM: assembly and contract manufacturing',
    'compute': 'Compute and semiconductors (on-robot and AI infrastructure)',
    'brain': 'Software: robot foundation models',
    'mw': 'Software: robot middleware, OS and fleet management',
    'data': 'Data: robot training data',
    'devtools': 'Software: data and MLOps tooling',
    'sim': 'Software: simulation and world models',
    'eval': 'Services: testing, safety and certification',
    'bigtech': 'Corporate program',
    'crypto': 'Crypto / decentralised physical infrastructure (DePIN)',
    'research': 'Research institute or public program',
}
STD_OVERRIDE = {
    # vertical robots that IFR does not count as service robots, or count elsewhere
    'Anduril': 'Defense autonomy (outside IFR service-robot scope)', 'Shield AI': 'Defense autonomy (outside IFR service-robot scope)',
    'Saronic': 'Defense autonomy (outside IFR service-robot scope)', 'Zipline': 'ISO 8373 / IFR: professional service robot (delivery drones)',
    'Nuro': 'Autonomous vehicle (outside IFR scope)', 'Aevex': 'Defense autonomy (outside IFR service-robot scope)',
    'Hadrian': 'Robotic manufacturing (factory operator)', 'Machina Labs': 'Robotic manufacturing (factory operator)',
    'Path Robotics': 'ISO 8373 / IFR: industrial robot (welding)',
    'Weave Robotics': 'ISO 8373 / IFR: consumer service robot', 'Sunday Robotics': 'ISO 8373 / IFR: consumer service robot', 'PokeBot': 'ISO 8373 / IFR: consumer service robot',
    '1X Technologies': 'ISO 8373 / IFR: service robot (humanoid; consumer and professional)',
}
def std_category(name, layer):
    return STD_OVERRIDE.get(name, STD_LAYER.get(layer, ''))

# Manual decisions after the Dec 2026 audit
POST_FIX = {
    'ABB Robotics': {'status': 't'},   # SoftBank deal not closed; China blocked the China business (Nov 2026)
}
US_FIX = {'Physicl': 0, 'Acumino': 0, 'AgriPass': 0, 'Gravis Robotics': 0}

# Core edition: the leading companies of each layer, all with a passed source check (not U)
CORE = [
 # infrastructure
 'NVIDIA', 'Qualcomm', 'Horizon Robotics (地平线)', 'D-Robotics', 'SiMa.ai', 'Lambda',
 'Scale AI (Physical AI)', 'Mecka AI', 'XDOF', 'Encord', 'Config', 'Build AI',
 'Foxglove', 'Rerun', 'Hugging Face LeRobot', 'Roboflow',
 'World Labs', 'Applied Intuition', 'Odyssey', 'Decart', 'Runway', 'AMI Labs', 'General Intuition',
 'Foretellix', 'FORT Robotics', 'SafeWorld', 'Robocurve',
 # supply chain
 'MP Materials', 'Vulcan Elements', 'Niron Magnetics',
 'Harmonic Drive Systems', 'Leaderdrive (绿的谐波)', 'Nabtesco', 'Schaeffler',
 'Hesai Group', 'Ouster', 'RealSense', 'Orbbec (奥比中光)',
 'Inspire Robots (因时机器人)', 'Sharpa', 'Psyonic', 'Mimic',
 'Jabil', 'Foxconn (Hon Hai)',
 # intelligence
 'Physical Intelligence', 'Skild AI', 'FieldAI', 'Genesis AI', 'Generalist AI', 'Mind Robotics', 'Dyna Robotics', 'Project Prometheus',
 'Intrinsic', 'Viam', 'Formic', 'Vention',
 # robots
 'FANUC', 'ABB Robotics', 'KUKA', 'Universal Robots (Teradyne Robotics)', 'Estun Automation (埃斯顿)', 'Aitu Zhiyuan Embodied Intelligence (艾图智元)', 'Kling AI (可灵)',
 'Figure AI', 'Tesla Optimus', 'Agility Robotics', 'Apptronik', '1X Technologies', 'Unitree Robotics', 'AgiBot', 'PokeBot', 'NEURA Robotics', 'LimX Dynamics (逐际动力)', 'Boston Dynamics',
 'Anduril', 'Shield AI', 'Saronic', 'Zipline', 'Hadrian', 'Bedrock Robotics', 'Path Robotics', 'Dexterity',
 # ecosystem
 'Google DeepMind', 'NVIDIA GR00T / Isaac', 'Amazon', 'Meta', 'OpenAI', 'Microsoft',
 'BitRobot (FrodoBots Lab)', 'peaq', 'XMAQUINA',
 'Mila (Quebec AI Institute)', 'LawZero (Yoshua Bengio)', 'Inria (Pinocchio · HUCEBOT)',
]
