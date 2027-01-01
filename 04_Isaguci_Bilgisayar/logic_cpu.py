"""Îsâgûcî-inspired virtual 8-bit computer with a categorical-logic coprocessor.
A modern set-theoretic interpretation of A/E/I/O; no automatic existential import.
"""
from dataclasses import dataclass,asdict
from itertools import product

@dataclass(frozen=True)
class Proposition:
    form:str
    subject:str
    predicate:str
    def __post_init__(self):
        if self.form not in "AEIO" or len(self.form)!=1:raise ValueError("A/E/I/O expected")
    def negate(self):
        return Proposition({"A":"O","E":"I","I":"E","O":"A"}[self.form],self.subject,self.predicate)

@dataclass(frozen=True)
class FivePredicables:
    """Concept definition: genus, species, differentia, proprium, accident."""
    cins:str
    tur:str
    fasil:str
    hassa:str
    araz:str

class Logic:
    def __init__(self):
        self.facts=[];self.definitions=[]
    def terms(self,extra):
        s={x for p in self.facts+extra for x in (p.subject,p.predicate)}
        for d in self.definitions:s.update(asdict(d).values())
        if len(s)>12:raise ValueError("Prototype supports at most 12 terms per query.")
        return sorted(s)
    @staticmethod
    def match(prop,t):
        s,p=t[prop.subject],t[prop.predicate]
        return {"A":not s or p,"E":not (s and p),"I":s and p,"O":s and not p}[prop.form]
    def witness(self,extra=()):
        """Return a finite satisfying model or None. One individual per existential suffices."""
        ps=self.facts+list(extra);terms=self.terms(list(extra))
        universal=[p for p in ps if p.form in "AE"]
        existential=[p for p in ps if p.form in "IO"]
        allowed=[]
        for bits in product([False,True],repeat=len(terms)):
            t=dict(zip(terms,bits))
            if not all(self.match(p,t) for p in universal):continue
            # Modeling decision: species = genus AND differentia; proprium is
            # a necessary characteristic, but accident places no general constraint.
            if not all(t[d.tur]==(t[d.cins] and t[d.fasil]) and (not t[d.tur] or t[d.hassa]) for d in self.definitions):continue
            allowed.append(t)
        if not allowed:return None
        model=[]
        for p in existential:
            example=next((t for t in allowed if self.match(p,t)),None)
            if example is None:return None
            if example not in model:model.append(example)
        if not model:model=[allowed[0]] # nonempty domain, possibly empty classes
        return model
    def query(self,p):
        if self.witness([p]) is None and self.witness([p.negate()]) is None:
            return {"status":"inconsistent","code":3,"countermodel":None,"supporting_model":None}
        yes=self.witness([p]);no=self.witness([p.negate()])
        if no is None:status,code="entailed",1
        elif yes is None:status,code="refuted",0
        else:status,code="unknown",2
        return {"status":status,"code":code,"countermodel":no,"supporting_model":yes}

# Basic gates, one-bit full adder, then eight-bit ripple carry.
def gate_and(a,b):return int(bool(a) and bool(b))
def gate_or(a,b):return int(bool(a) or bool(b))
def gate_not(a):return int(not bool(a))
def gate_xor(a,b):return gate_and(gate_or(a,b),gate_not(gate_and(a,b)))
def full_adder(a,b,carry):
    x=gate_xor(a,b)
    return gate_xor(x,carry),gate_or(gate_and(a,b),gate_and(x,carry))
def add8(a,b):
    result=carry=0
    for i in range(8):
        bit,carry=full_adder((a>>i)&1,(b>>i)&1,carry);result|=bit<<i
    return result,carry
def bitop(a,b,op):
    value=0
    for i in range(8):
        x=(a>>i)&1;y=(b>>i)&1
        result=gate_not(x) if op=="NOT" else {"AND":gate_and,"OR":gate_or,"XOR":gate_xor}[op](x,y)
        value|=result<<i
    return value

class CPU:
    """4 registers, 16-byte RAM, PC, IR, Z/C flags and logical coprocessor."""
    def __init__(self,program):
        self.program=program;self.reg=[0]*4;self.ram=[0]*16;self.pc=0;self.ir=None;self.zero=True;self.carry=0
        self.logic=Logic();self.halted=False;self.trace=[];self.outputs=[]
    @staticmethod
    def validate_index(i,n):
        if not isinstance(i,int) or isinstance(i,bool) or not 0<=i<n:raise ValueError("index out of range")
        return i
    def read(self,r):return self.reg[self.validate_index(r,4)]
    def write(self,r,value,carry=0):
        if not isinstance(value,int) or not 0<=value<=255:raise ValueError("8-bit value expected")
        self.reg[self.validate_index(r,4)]=value;self.zero=value==0;self.carry=carry
    def step(self):
        if self.halted:raise RuntimeError("CPU halted")
        oldpc=self.pc;self.ir=self.program[self.validate_index(self.pc,len(self.program))]
        op,*args=self.ir;self.pc+=1;note=None
        if op=="LOADI":self.write(args[0],args[1])
        elif op=="LOAD":self.write(args[0],self.ram[self.validate_index(args[1],16)])
        elif op=="STORE":self.ram[self.validate_index(args[1],16)]=self.read(args[0])
        elif op=="ADD":
            value,carry=add8(self.read(args[1]),self.read(args[2]));self.write(args[0],value,carry)
        elif op in {"AND","OR","XOR"}:self.write(args[0],bitop(self.read(args[1]),self.read(args[2]),op))
        elif op=="NOT":self.write(args[0],bitop(self.read(args[1]),0,op))
        elif op=="CMP":self.zero=self.read(args[0])==self.read(args[1]);self.carry=0
        elif op=="JMP":self.pc=self.validate_index(args[0],len(self.program))
        elif op=="JZ":
            if self.zero:self.pc=self.validate_index(args[0],len(self.program))
        elif op=="FACT":
            self.logic.facts.append(Proposition(*args));note={"fact":asdict(self.logic.facts[-1])}
        elif op=="DEFINE":
            self.logic.definitions.append(FivePredicables(*args));note={"definition":asdict(self.logic.definitions[-1])}
        elif op=="QUERY":
            r,form,s,p=args;note=self.logic.query(Proposition(form,s,p));self.write(r,note["code"])
        elif op=="PRINT":
            self.outputs.append(self.read(args[0]))
        elif op=="HALT":self.halted=True
        else:raise ValueError("unknown opcode: "+op)
        row={"pc":oldpc,"ir":self.ir,"next_pc":self.pc,"registers":self.reg.copy(),"Z":self.zero,"C":self.carry,"note":note}
        self.trace.append(row);return row
    def run(self,max_steps=1024):
        for _ in range(max_steps):
            self.step()
            if self.halted:return self.trace
        raise RuntimeError("instruction budget exceeded")
