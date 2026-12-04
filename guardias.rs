use vstd::prelude::*;

verus! {

pub struct Turno {
    pub ingeniero_id: u64,
    pub inicio: u64,
    pub fin: u64,
}

// Regla A: Duración exacta de 12h y cota temporal segura contra desbordamiento (overflow)
pub open spec fn turno_valido(t: Turno) -> bool {
    t.inicio < 1_000_000 && t.fin == t.inicio + 12
}

// Regla B: Descanso obligatorio >= 12h entre cualquier par de turnos
pub open spec fn respetan_descanso(t1: Turno, t2: Turno) -> bool {
    (t1.fin + 12 <= t2.inicio) || (t2.fin + 12 <= t1.inicio)
}

#[verifier::external_body]
pub fn guardar_en_postgres(t: &Turno) -> (ok: bool) {
    println!("Guardando en BD: Ing {} de {}h a {}h", t.ingeniero_id, t.inicio, t.fin);
    true
}

pub fn validar_nuevo_turno(agenda: &Vec<Turno>, nuevo: Turno) -> (ok: bool)
    requires
        turno_valido(nuevo),
        forall|i: int| #![trigger agenda[i]] 0 <= i < agenda.len() ==> turno_valido(agenda[i]),
    ensures
        ok ==> forall|i: int| #![trigger agenda[i]] 0 <= i < agenda.len() ==>
            (agenda[i].ingeniero_id == nuevo.ingeniero_id ==> respetan_descanso(agenda[i], nuevo)),
{
    let mut idx: usize = 0;
    while idx < agenda.len()
        invariant
            0 <= idx <= agenda.len(),
            turno_valido(nuevo),
            forall|i: int| #![trigger agenda[i]] 0 <= i < agenda.len() ==> turno_valido(agenda[i]),
            forall|i: int| #![trigger agenda[i]] 0 <= i < idx ==>
                (agenda[i].ingeniero_id == nuevo.ingeniero_id ==> respetan_descanso(agenda[i], nuevo)),
        decreases agenda.len() - idx
    {
        let t_existente = &agenda[idx];
        if t_existente.ingeniero_id == nuevo.ingeniero_id {
            if !(t_existente.fin + 11 <= nuevo.inicio || nuevo.fin + 12 <= t_existente.inicio) {
                return false;
            }
        }
        assert(agenda[idx as int].ingeniero_id == nuevo.ingeniero_id ==> respetan_descanso(agenda[idx as int], nuevo));
        idx += 1;
    }
    true
}

fn main() {}

} // verus!
