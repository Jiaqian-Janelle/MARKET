"""Map every company to a taxonomy industry (data/source/taxonomy.json).
Old 18-layer keys map by default; COMPANY overrides win. New companies carry their own industry."""
DEFAULT = {
    'compute': 'logic_accel', 'data': 'physical_ai_tooling', 'devtools': 'physical_ai_tooling', 'sim': 'world_models_sim',
    'eval': 'physical_ai_tooling', 'materials': 'rare_earth_magnets', 'motion': 'components', 'sensing': 'power_sensing_semis',
    'hands': 'components', 'mfg': 'contract_manufacturing', 'brain': 'robot_models', 'mw': 'deployment_raas',
    'industrial': 'industrial_cobots', 'humanoid': 'humanoids', 'vertical': 'vertical_robots', 'bigtech': 'bigtech_programs',
    'crypto': 'crypto_networks', 'research': 'research_public',
}
COMPANY = {
    'Lambda': 'cloud_gpu',
    'Anduril': 'defense_autonomy', 'Shield AI': 'defense_autonomy', 'Saronic': 'defense_autonomy',
    'Zipline': 'mobile_logistics', 'Dexterity': 'mobile_logistics', 'Path Robotics': 'industrial_cobots',
    'Formic': 'deployment_raas', 'Vention': 'industrial_cobots',
}
