from ase.db import connect
from itertools import chain, combinations
from ase.formula import Formula
import re
from ase.pourbaix import Pourbaix
from ase.calculators.singlepoint import SinglePointCalculator
#reading the database
#db='hse_final.db'
#db='pbe_final.db'
#db='pbesol.db'
#db='done.db'
#get chemical symbols
def get_chemsys(material,pbx=False):
    elements = set(Formula(material).count().keys())
    if pbx:
        elements.update(['H', 'O'])
    chemsys = list(
        chain.from_iterable(
            [combinations(elements, i+1) for i,_ in enumerate(list(elements))]
        )
    )
    return chemsys

def parse_formula(formula):
    elements = re.findall(r'([A-Z][a-z]*)(\d*)', formula)
    return dict([(el, int(cnt) if cnt else 1) for el, cnt in elements])

#get the energies per atom of the elemental phases
def get_element_energies(db_name):
    db=connect(db_name)
    element_energies = {}
    for row in db.select('nspecies=1'):  # Single element
        element_energies[list(parse_formula(row.formula).keys())[0]] = row.energy / row.natoms
    return element_energies

def get_formation_energy(material,db_name,per_atom=True,element_energies=None,energy=None):
    # the energies of the elemental phases and the energy of the material can be given,
    # so that the database is not read again for every material
    if element_energies is None:
        element_energies = get_element_energies(db_name)
    count=Formula(material).count()
    elem_energy = sum([element_energies[s] * n for s, n in count.items()])
    if energy is None:
        energy=connect(db_name).get(formula=material).energy
    form_energy=(energy-elem_energy)
    if per_atom:
        natoms=sum(count.values())
        return form_energy/natoms
    else:
        return form_energy
#get dictionary of all solid phases w.r.t the target material
def get_solid_refs(material, db_name):
    db = connect(db_name)
    refs = {}
    for subsys in get_chemsys(material,pbx=True):
        nspecies = len(subsys)
        query_str = ",".join(subsys) + f',nspecies={nspecies}'
        for row in db.select(query_str):
            refs[row.formula]=row.energy
    return refs

#get solvated references from ASE database
def get_solvated_refs(material):
    from ase.phasediagram import solvated
    ref_dct = {}
    solv = solvated(material)
    for name, energy in solv:
        if name not in ['H+(aq)', 'H2O(aq)']:
            ref_dct[name] = energy
    return ref_dct

#get complete formation energy dictionary for Pourbaix analysis 
def get_refs_formation(material,db_name):
    refs=get_solid_refs(material,db_name)
    # the elemental phases are read from the database once, for all the phases
    element_energies=get_element_energies(db_name)
    form_dict={}
    for phase, energy in refs.items():
        form_dict[phase]=get_formation_energy(
            phase,db_name,per_atom=False,element_energies=element_energies,energy=energy
        )
    form_dict.update(get_solvated_refs(material))
    return form_dict


#get Pourbaix Energy
def get_pourbaix_energy(material,db_name,U=1.23,pH=0):
    refs=get_refs_formation(material,db_name)
    pb=Pourbaix(material,refs)
    # the energy of the material relative to the most stable phases,
    # for the formula of the material as it is given (not reduced)
    gpbx=pb.get_pourbaix_energy(U,pH)[0]
    gpbx_per_atom=gpbx/pb.material.natoms
    return gpbx_per_atom


##### These functions are used to figure out which energies need to be calculated

#get the formulas of all the phases whose energies are needed for the Pourbaix energy
#of the material, with the information whether the energy is in the database:
#the elemental phases, and the solid phases w.r.t the target material
def get_needed_phases(material, db_name):
    db = connect(db_name)
    has_energy = {}
    for row in db.select('nspecies=1'):  # Single element
        has_energy[row.formula] = row.get('energy') is not None
    for subsys in get_chemsys(material,pbx=True):
        nspecies = len(subsys)
        query_str = ",".join(subsys) + f',nspecies={nspecies}'
        for row in db.select(query_str):
            has_energy[row.formula] = row.get('energy') is not None
    return has_energy

def get_pourbaix_energy_dry(material,db_name,U=1.23,pH=0):
    return set(get_needed_phases(material, db_name))

def formulas_need_calculated(material, db_name):
    has_energy = get_needed_phases(material, db_name)
    return {formula for formula, known in has_energy.items() if not known}

def update_energy(formula, energy, db_name):
    db=connect(db_name)
    id = db.get(formula=formula).id
    atoms = db.get(id=id).toatoms()
    atoms.calc = SinglePointCalculator(atoms, energy = energy)
    db.update(id, atoms = atoms)
    return

def remove_energy(formula, db_name):
    db=connect(db_name)
    id = db.get(formula=formula).id
    atoms = db.get(id=id).toatoms()
    atoms.calc = None
    db.update(id, atoms = atoms)
    return
