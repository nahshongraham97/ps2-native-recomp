from pathlib import Path
R=Path(__file__).resolve().parent
s=(R/'run_focused01.py').read_text().replace("O=R/'focused01'","O=R/'focused02'")
a="('game_records_main',[B/'test_native_retail_game_records_main.exe',F])"
b="('game_records_main',[B/'test_native_retail_game_records_main.exe',P/'private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon'])"
assert s.count(a)==1
(R/'run_focused02.py').write_text(s.replace(a,b),newline='\n')

