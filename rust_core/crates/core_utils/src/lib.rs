//! Example domain crate.
//!
//! Put CPU-bound business logic in crates like this one and expose it from
//! `rust_core_pyo3`. Keeping it free of PyO3 types means it can be unit tested
//! with plain `cargo test` and reused outside Python.

/// Return a copy of `input`.
///
/// This is the smallest possible round trip through the FFI boundary: the input
/// slice borrows Python's buffer without copying, and the returned `Vec` is copied
/// once into a new Python `bytes` object. Replace the body with real work.
pub fn process_raw_bytes_impl(input: &[u8]) -> Vec<u8> {
    input.to_vec()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn returns_the_input_unchanged() {
        assert_eq!(process_raw_bytes_impl(b"lightning"), b"lightning");
        assert!(process_raw_bytes_impl(b"").is_empty());
    }
}
