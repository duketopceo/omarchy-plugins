//! Runs the Blood module as sealed WebAssembly.
//!
//! Blood is pre-alpha, so nothing it does is trusted: the module may import
//! nothing, each call has limited time and memory, and an instance that
//! misbehaves is thrown away. Only numbers go in and come out.

use std::fmt;
use wasmi::{Config, Engine, Instance, Linker, Module, Store, StoreLimits, StoreLimitsBuilder};

const FUEL_PER_CALL: u64 = 20_000_000;
const MAX_MEMORY: usize = 16 * 1024 * 1024;
const MAX_TABLE: usize = 1024;
const ALIGN: i32 = 16;

#[derive(Debug, PartialEq, Eq)]
pub enum CoreError {
    /// The module cannot be loaded at all.
    Unusable(String),
    /// The module trapped, ran out of time or memory, or broke the calling rules.
    Fault(String),
    /// The module looked at the numbers and said no.
    Refused(i32),
}

impl fmt::Display for CoreError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Unusable(why) => write!(f, "core cannot be loaded: {why}"),
            Self::Fault(why) => write!(f, "core failed: {why}"),
            Self::Refused(code) => write!(f, "core refused the input ({code})"),
        }
    }
}

fn unusable(e: impl fmt::Display) -> CoreError {
    CoreError::Unusable(e.to_string())
}

fn fault(e: impl fmt::Display) -> CoreError {
    CoreError::Fault(e.to_string())
}

struct Live {
    store: Store<StoreLimits>,
    instance: Instance,
}

pub struct Core {
    engine: Engine,
    module: Module,
    live: Option<Live>,
}

impl Core {
    pub fn new(wasm: &[u8]) -> Result<Self, CoreError> {
        let mut config = Config::default();
        config.consume_fuel(true);
        let engine = Engine::new(&config);
        let module = Module::new(&engine, wasm).map_err(unusable)?;
        if let Some(import) = module.imports().next() {
            return Err(CoreError::Unusable(format!(
                "it imports {}.{}",
                import.module(),
                import.name()
            )));
        }
        let mut core = Self {
            engine,
            module,
            live: None,
        };
        core.live = Some(core.start()?);
        Ok(core)
    }

    fn start(&self) -> Result<Live, CoreError> {
        let limits = StoreLimitsBuilder::new()
            .memory_size(MAX_MEMORY)
            .instances(1)
            .memories(1)
            .tables(1)
            .table_elements(MAX_TABLE)
            .trap_on_grow_failure(true)
            .build();
        let mut store = Store::new(&self.engine, limits);
        store.limiter(|limits| limits);
        store.set_fuel(FUEL_PER_CALL).map_err(unusable)?;
        let instance = Linker::new(&self.engine)
            .instantiate_and_start(&mut store, &self.module)
            .map_err(unusable)?;
        if let Ok(init) = instance.get_typed_func::<(), ()>(&store, "__wasm_call_ctors") {
            init.call(&mut store, ()).map_err(unusable)?;
        }
        Ok(Live { store, instance })
    }

    /// Throws the instance away; the next call starts a fresh one.
    pub fn discard(&mut self) {
        self.live = None;
    }

    /// Calls `name` with `input` and returns the numbers it wrote, at most
    /// `capacity` of them, every one finite.
    pub fn call(
        &mut self,
        name: &str,
        input: &[f64],
        capacity: usize,
    ) -> Result<Vec<f64>, CoreError> {
        let mut live = match self.live.take() {
            Some(live) => live,
            None => self.start()?,
        };
        let result = live.call(name, input, capacity);
        if !matches!(result, Err(CoreError::Fault(_))) {
            self.live = Some(live);
        }
        result
    }
}

impl Live {
    fn call(&mut self, name: &str, input: &[f64], capacity: usize) -> Result<Vec<f64>, CoreError> {
        let Self { store, instance } = self;
        store.set_fuel(FUEL_PER_CALL).map_err(fault)?;
        let memory = instance
            .get_memory(&*store, "memory")
            .ok_or_else(|| fault("no memory"))?;
        let alloc = instance
            .get_typed_func::<(i32, i32), i32>(&*store, "blood_alloc")
            .map_err(fault)?;
        let free = instance
            .get_typed_func::<(i32, i32), ()>(&*store, "blood_free")
            .map_err(fault)?;
        let run = instance
            .get_typed_func::<(i32, i32, i32, i32), i32>(&*store, name)
            .map_err(fault)?;

        let in_len = i32::try_from(input.len()).map_err(fault)?;
        let out_len = i32::try_from(capacity).map_err(fault)?;
        let in_size = in_len
            .checked_mul(8)
            .ok_or_else(|| fault("too much input"))?;
        let out_size = out_len
            .checked_mul(8)
            .ok_or_else(|| fault("too much output"))?;

        let in_ptr = alloc.call(&mut *store, (in_size, ALIGN)).map_err(fault)?;
        let out_ptr = alloc.call(&mut *store, (out_size, ALIGN)).map_err(fault)?;
        if in_ptr == 0 || out_ptr == 0 {
            return Err(fault("out of memory"));
        }
        let bytes: Vec<u8> = input.iter().flat_map(|x| x.to_le_bytes()).collect();
        memory
            .write(&mut *store, in_ptr as u32 as usize, &bytes)
            .map_err(fault)?;

        let wrote = run
            .call(&mut *store, (in_ptr, in_len, out_ptr, out_len))
            .map_err(fault)?;
        let result = match usize::try_from(wrote) {
            Err(_) => Err(CoreError::Refused(wrote)),
            Ok(n) if n > capacity => return Err(fault("it claims more output than it was given")),
            Ok(n) => {
                let mut bytes = vec![0; n * 8];
                memory
                    .read(&*store, out_ptr as u32 as usize, &mut bytes)
                    .map_err(fault)?;
                let numbers: Vec<f64> = bytes
                    .as_chunks::<8>()
                    .0
                    .iter()
                    .map(|b| f64::from_le_bytes(*b))
                    .collect();
                if numbers.iter().any(|x| !x.is_finite()) {
                    return Err(fault("it returned a number that is not finite"));
                }
                Ok(numbers)
            }
        };
        free.call(&mut *store, (in_ptr, in_size)).map_err(fault)?;
        free.call(&mut *store, (out_ptr, out_size)).map_err(fault)?;
        result
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A module with one good function, and `bad` doing whatever the test wants.
    fn module(bad: &str) -> Core {
        let text = format!(
            r#"(module
              (memory (export "memory") 1)
              (func (export "blood_alloc") (param i32 i32) (result i32) (i32.const 1024))
              (func (export "blood_free") (param i32 i32))
              (func (export "good") (param i32 i32 i32 i32) (result i32)
                (f64.store (local.get 2) (f64.const 7)) (i32.const 1))
              (func (export "bad") (param i32 i32 i32 i32) (result i32) {bad}))"#
        );
        Core::new(&wat::parse_str(text).unwrap()).unwrap()
    }

    fn faults_then_recovers(bad: &str) {
        let mut core = module(bad);
        let result = core.call("bad", &[1.0], 1);
        assert!(matches!(result, Err(CoreError::Fault(_))), "{result:?}");
        assert_eq!(core.call("good", &[1.0], 1), Ok(vec![7.0]));
    }

    #[test]
    fn a_module_that_imports_anything_is_refused() {
        let wasm = wat::parse_str(r#"(module (import "env" "open" (func)))"#).unwrap();
        assert!(matches!(Core::new(&wasm), Err(CoreError::Unusable(_))));
    }

    #[test]
    fn bytes_that_are_not_wasm_are_refused() {
        assert!(matches!(Core::new(b"nope"), Err(CoreError::Unusable(_))));
    }

    #[test]
    fn an_endless_loop_is_stopped() {
        faults_then_recovers("(loop $l (br $l)) (i32.const 0)");
    }

    #[test]
    fn endless_recursion_is_stopped() {
        faults_then_recovers(
            "(call 3 (local.get 0) (local.get 1) (local.get 2) (local.get 3)) (i32.const 1) (i32.add)",
        );
    }

    #[test]
    fn a_read_outside_memory_is_stopped() {
        faults_then_recovers("(i32.load (i32.const 0x7fffffff))");
    }

    #[test]
    fn a_memory_grab_is_stopped() {
        faults_then_recovers("(memory.grow (i32.const 4096))");
    }

    #[test]
    fn a_huge_table_is_refused() {
        let wasm = wat::parse_str("(module (table 200000000 funcref))").unwrap();
        assert!(matches!(Core::new(&wasm), Err(CoreError::Unusable(_))));
    }

    #[test]
    fn nan_is_not_passed_on() {
        faults_then_recovers("(f64.store (local.get 2) (f64.const nan)) (i32.const 1)");
    }

    #[test]
    fn a_false_output_length_is_not_believed() {
        faults_then_recovers("(i32.const 2)");
    }

    #[test]
    fn a_refusal_is_not_a_fault() {
        let mut core = module("(i32.const -2)");
        assert_eq!(core.call("bad", &[], 1), Err(CoreError::Refused(-2)));
    }

    #[test]
    fn a_missing_function_is_an_error() {
        let mut core = module("(i32.const 0)");
        assert!(core.call("absent", &[], 1).is_err());
        assert_eq!(core.call("good", &[], 1), Ok(vec![7.0]));
    }
}
