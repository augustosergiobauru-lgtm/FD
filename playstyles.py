"""Original FD gameplay traits, versioned independently of overall."""
import sqlite3, pathlib, json, math
ROOT=pathlib.Path(__file__).resolve().parent
# id, category, label, event, beneficiary, base relative odds multiplier increment
STYLES=[
('curve','attack','Finalização colocada','curl_shot','field',.06),
('clinical','attack','Finalizador','close_shot','field',.06),
('distance','attack','Artilheiro de longe','long_shot','field',.05),
('volley','attack','Voleio preciso','volley','field',.06),
('header','attack','Cabeceador ofensivo','header_shot','field',.06),
('first_touch','attack','Domínio orientado','first_touch','field',.05),
('poacher','attack','Oportunista','rebound_shot','field',.05),
('weak_foot','attack','Ambidestro','weak_foot_shot','field',.06),
('maestro','creation','Maestro','through_pass','field',.06),
('switch','creation','Virada de jogo','switch_pass','field',.05),
('cross','creation','Cruzador','cross','field',.06),
('short_pass','creation','Conexão curta','short_pass','field',.05),
('vision','creation','Visão de jogo','creative_pass','field',.05),
('dribbler','creation','Driblador','dribble','field',.06),
('improvise','creation','Improvisador','trick_dribble','field',.06),
('specialist','creation','Especialista','set_piece','field',.06),
('wall','defense','Muralha','block','field',.06),
('intercept','defense','Leitor de passes','intercept','field',.06),
('tackle','defense','Bote preciso','standing_tackle','field',.06),
('slide','defense','Carrinho limpo','sliding_tackle','field',.05),
('mark','defense','Sombra','marking','field',.05),
('cover','defense','Cobertura','cover','field',.05),
('aerial','physical','Dominador aéreo','aerial_duel','field',.06),
('sprint','physical','Velocista','sprint_duel','field',.06),
('burst','physical','Arranque','acceleration_duel','field',.06),
('balance','physical','Equilibrado','balance_duel','field',.05),
('strength','physical','Força no contato','shield_ball','field',.05),
('engine','physical','Incansável','stamina_cost','field',.05),
('leader','mental','Líder','morale_recovery','field',.05),
('calm','mental','Sangue frio','pressure_action','field',.05),
('anticipate','mental','Antecipador','anticipation','field',.05),
('comeback','mental','Reação decisiva','trailing_action','field',.04),
('focus','mental','Concentração','late_action','field',.04),
('teamwork','mental','Coletivo','support_run','field',.05),
('reflex','goalkeeper','Reflexo felino','close_save','GK',.06),
('reach','goalkeeper','Alcance elástico','long_save','GK',.06),
('sweeper','goalkeeper','Goleiro líbero','sweep','GK',.05),
('claim','goalkeeper','Dono da área','claim_cross','GK',.06),
('distribution','goalkeeper','Reposição precisa','keeper_pass','GK',.05),
('penalty','goalkeeper','Pegador de pênaltis','penalty_save','GK',.06)]
LEVEL={1:1,2:1.65,3:2.2}
def effect(probability,level,base):
    if not math.isfinite(probability) or not 0<=probability<=1 or level not in LEVEL: raise ValueError('invalid effect')
    # Odds adjustment preserves 0 and 1 and avoids additive probability inflation.
    m=1+base*LEVEL[level]
    return probability*m/(1-probability+probability*m)
def stamina(cost,level,base):
    if not math.isfinite(cost) or cost<0 or level not in LEVEL: raise ValueError('invalid cost')
    return cost*(1-base*LEVEL[level])
def install(db):
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript("""
    CREATE TABLE IF NOT EXISTS playstyles(id TEXT PRIMARY KEY,category TEXT NOT NULL,label TEXT NOT NULL,event TEXT NOT NULL UNIQUE,beneficiary TEXT NOT NULL,base REAL NOT NULL CHECK(base>0 AND base<=0.1));
    CREATE TABLE IF NOT EXISTS version_playstyles(version_id TEXT NOT NULL REFERENCES versions(id),style_id TEXT NOT NULL REFERENCES playstyles(id),level INTEGER NOT NULL CHECK(level BETWEEN 1 AND 3),evidence TEXT NOT NULL CHECK(length(trim(evidence))>0),approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1)),PRIMARY KEY(version_id,style_id));
    CREATE TABLE IF NOT EXISTS career_playstyle_progress(career_id TEXT NOT NULL,version_id TEXT NOT NULL REFERENCES versions(id),style_id TEXT NOT NULL REFERENCES playstyles(id),xp INTEGER NOT NULL DEFAULT 0 CHECK(xp>=0),level INTEGER NOT NULL DEFAULT 0 CHECK(level BETWEEN 0 AND 3),PRIMARY KEY(career_id,version_id,style_id));
    CREATE TRIGGER IF NOT EXISTS style_position_insert BEFORE INSERT ON version_playstyles
    WHEN EXISTS(SELECT 1 FROM versions v JOIN playstyles p ON p.id=NEW.style_id WHERE v.id=NEW.version_id AND ((v.position='GK' AND p.beneficiary='field') OR (v.position<>'GK' AND p.beneficiary='GK')))
    BEGIN SELECT RAISE(ABORT,'incompatible position'); END;
    CREATE TRIGGER IF NOT EXISTS style_position_update BEFORE UPDATE ON version_playstyles
    WHEN EXISTS(SELECT 1 FROM versions v JOIN playstyles p ON p.id=NEW.style_id WHERE v.id=NEW.version_id AND ((v.position='GK' AND p.beneficiary='field') OR (v.position<>'GK' AND p.beneficiary='GK')))
    BEGIN SELECT RAISE(ABORT,'incompatible position'); END;
    """)
    db.executemany('INSERT OR IGNORE INTO playstyles VALUES (?,?,?,?,?,?)',STYLES)
    db.commit()
def train(db,career_id,version_id,style_id,mode,xp):
    if mode!='treinador' or not isinstance(xp,int) or isinstance(xp,bool) or not 1<=xp<=100: raise ValueError('training unavailable')
    row=db.execute('SELECT v.position,p.beneficiary FROM versions v,playstyles p WHERE v.id=? AND p.id=?',(version_id,style_id)).fetchone()
    if not row or (row[0]=='GK')!=(row[1]=='GK'): raise ValueError('incompatible position')
    with db:
        db.execute('INSERT OR IGNORE INTO career_playstyle_progress(career_id,version_id,style_id) VALUES (?,?,?)',(career_id,version_id,style_id))
        db.execute('UPDATE career_playstyle_progress SET xp=min(600,xp+?) WHERE career_id=? AND version_id=? AND style_id=?',(xp,career_id,version_id,style_id))
        db.execute('UPDATE career_playstyle_progress SET level=CASE WHEN xp>=600 THEN 2 WHEN xp>=200 THEN 1 ELSE 0 END WHERE career_id=? AND version_id=? AND style_id=?',(career_id,version_id,style_id))
    return db.execute('SELECT xp,level FROM career_playstyle_progress WHERE career_id=? AND version_id=? AND style_id=?',(career_id,version_id,style_id)).fetchone()
if __name__=='__main__':
    with sqlite3.connect(ROOT/'fd_ratings.sqlite') as db:
        install(db)
        print(json.dumps({'styles':db.execute('SELECT count(*) FROM playstyles').fetchone()[0],'categories':dict(db.execute('SELECT category,count(*) FROM playstyles GROUP BY category')),'assigned':db.execute('SELECT count(*) FROM version_playstyles').fetchone()[0],'integrity':db.execute('PRAGMA integrity_check').fetchone()[0],'foreign_key_errors':len(db.execute('PRAGMA foreign_key_check').fetchall())},indent=2))
