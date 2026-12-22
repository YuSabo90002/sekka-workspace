// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The factory: `org.freedesktop.IBus.Factory` at
//! `/org/freedesktop/IBus/Factory`, which makes one engine object per
//! `CreateEngine`

use crate::config::SharedConfig;
use crate::engine::{configure, EngineService, GuideClock, SekkaEngine};
use crate::notify::Notices;
use crate::sekka_ffi::{Context, Dictionaries};
use async_executor::Executor;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::{Arc, Mutex, PoisonError};
use zbus::zvariant::OwnedObjectPath;
use zbus::{fdo, interface, ObjectServer};

/// The object path the factory is served at
pub const FACTORY_PATH: &str = "/org/freedesktop/IBus/Factory";

/// The name of the one engine this component has
pub const ENGINE_NAME: &str = "sekka";

/// The object path of the `n`th engine object
pub fn engine_path(n: u32) -> String {
    format!("/org/freedesktop/IBus/Engine/{n}")
}

/// The `org.freedesktop.IBus.Factory` interface
pub struct SekkaFactory {
    dictionaries: Arc<Mutex<Dictionaries>>,
    executor: Arc<Executor<'static>>,
    config: SharedConfig,
    notices: Notices,
    next_id: u32,
}

impl SekkaFactory {
    /// A factory whose engines share `dictionaries`, the settings `config`
    /// and the failure notices `notices`, and run their real-time guide
    /// timers on `executor`
    pub fn new(
        dictionaries: Arc<Mutex<Dictionaries>>,
        executor: Arc<Executor<'static>>,
        config: SharedConfig,
        notices: Notices,
    ) -> SekkaFactory {
        SekkaFactory {
            dictionaries,
            executor,
            config,
            notices,
            next_id: 1,
        }
    }
}

#[interface(name = "org.freedesktop.IBus.Factory", spawn = false)]
impl SekkaFactory {
    /// Makes an engine object for the engine `name` (only `sekka`) and returns
    /// its path; each call reads the settings file again (a new problem in it
    /// is notified from a spawned task) and gets a new object, whose context
    /// has the key settings it gives
    async fn create_engine(
        &mut self,
        #[zbus(object_server)] server: &ObjectServer,
        name: String,
    ) -> fdo::Result<OwnedObjectPath> {
        if name != ENGINE_NAME {
            return Err(fdo::Error::InvalidArgs(format!(
                "this component has no engine other than {ENGINE_NAME}"
            )));
        }
        let dictionaries = &self.dictionaries;
        let config = &self.config;
        let notices = &self.notices;
        let (ctx, generation, layout) = catch_unwind(AssertUnwindSafe(|| {
            config.refresh();
            let snapshot = config.snapshot();
            notices.update_config(&snapshot.problem);
            let mut ctx = Context::new()?;
            let layout = configure(&mut ctx, &snapshot.settings);
            ctx.set_dictionaries(&dictionaries.lock().unwrap_or_else(PoisonError::into_inner));
            Some((ctx, snapshot.generation, layout))
        }))
        .ok()
        .flatten()
        .ok_or_else(|| fdo::Error::Failed("cannot create a Sekka context".into()))?;

        let id = self.next_id;
        self.next_id = self.next_id.wrapping_add(1).max(1);
        let path = OwnedObjectPath::try_from(engine_path(id))
            .map_err(|e| fdo::Error::Failed(e.to_string()))?;
        server
            .at(
                &path,
                SekkaEngine::new(
                    ctx,
                    GuideClock::new(Arc::clone(&self.executor), path.clone()),
                    self.config.clone(),
                    generation,
                    layout,
                    self.notices.clone(),
                ),
            )
            .await
            .map_err(|e| fdo::Error::Failed(e.to_string()))?;
        server
            .at(&path, EngineService::new(path.clone()))
            .await
            .map_err(|e| fdo::Error::Failed(e.to_string()))?;
        Ok(path)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn engine_paths_are_numbered() {
        assert_eq!(engine_path(1), "/org/freedesktop/IBus/Engine/1");
        assert_eq!(engine_path(12), "/org/freedesktop/IBus/Engine/12");
        assert!(OwnedObjectPath::try_from(engine_path(3)).is_ok());
    }
}
