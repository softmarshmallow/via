// SPIKE: std::fs stand-in. Native passes through; wasm reads an in-memory map.
#[cfg(not(target_arch="wasm32"))] pub use std::fs::*;
use std::path::{Path,PathBuf,Component};
#[allow(dead_code)]
fn norm(p:&Path)->PathBuf{let mut o=PathBuf::from("/");for c in p.components(){match c{Component::Normal(s)=>o.push(s),Component::ParentDir=>{o.pop();},_=>{}}}o}
pub trait PathX{fn v_is_file(&self)->bool;fn v_is_dir(&self)->bool;}
#[cfg(not(target_arch="wasm32"))]
impl PathX for Path{fn v_is_file(&self)->bool{self.is_file()}fn v_is_dir(&self)->bool{self.is_dir()}}
#[cfg(target_arch="wasm32")] pub use mem::*;
#[cfg(target_arch="wasm32")] mod mem{
 use super::*;use std::{io,collections::{BTreeMap,BTreeSet},sync::Mutex,ffi::OsString};
 static M:Mutex<BTreeMap<PathBuf,Vec<u8>>>=Mutex::new(BTreeMap::new());
 fn nf()->io::Error{io::Error::from(io::ErrorKind::NotFound)}
 impl PathX for Path{
  fn v_is_file(&self)->bool{M.lock().unwrap().contains_key(&norm(self))}
  fn v_is_dir(&self)->bool{let n=norm(self);M.lock().unwrap().range(n.clone()..).take(2).any(|(k,_)|k!=&n&&k.starts_with(&n))||M.lock().unwrap().keys().any(|k|k!=&n&&k.starts_with(&n))}}
 pub fn read<P:AsRef<Path>>(p:P)->io::Result<Vec<u8>>{M.lock().unwrap().get(&norm(p.as_ref())).cloned().ok_or_else(nf)}
 pub fn write<P:AsRef<Path>,B:AsRef<[u8]>>(p:P,b:B)->io::Result<()>{M.lock().unwrap().insert(norm(p.as_ref()),b.as_ref().to_vec());Ok(())}
 pub fn canonicalize<P:AsRef<Path>>(p:P)->io::Result<PathBuf>{let n=norm(p.as_ref());if n.v_is_file()||n.v_is_dir(){Ok(n)}else{Err(nf())}}
 pub fn rename<P:AsRef<Path>,Q:AsRef<Path>>(a:P,b:Q)->io::Result<()>{let mut m=M.lock().unwrap();let v=m.remove(&norm(a.as_ref())).ok_or_else(nf)?;m.insert(norm(b.as_ref()),v);Ok(())}
 pub fn remove_file<P:AsRef<Path>>(a:P)->io::Result<()>{M.lock().unwrap().remove(&norm(a.as_ref())).map(|_|()).ok_or_else(nf)}
 pub fn create_dir_all<P:AsRef<Path>>(_:P)->io::Result<()>{Ok(())}
 pub fn remove_dir_all<P:AsRef<Path>>(_:P)->io::Result<()>{Ok(())}
 pub struct DirEntry(PathBuf);
 #[derive(Clone,Copy)] pub struct FT(bool);
 impl FT{pub fn is_dir(&self)->bool{self.0}pub fn is_file(&self)->bool{!self.0}pub fn is_symlink(&self)->bool{false}}
 impl DirEntry{pub fn path(&self)->PathBuf{self.0.clone()}pub fn file_name(&self)->OsString{self.0.file_name().unwrap().to_owned()}pub fn file_type(&self)->io::Result<FT>{Ok(FT(self.0.v_is_dir()))}}
 pub fn read_dir<P:AsRef<Path>>(p:P)->io::Result<std::vec::IntoIter<io::Result<DirEntry>>>{let n=norm(p.as_ref());let d=n.components().count();let s:BTreeSet<PathBuf>=M.lock().unwrap().keys().filter(|k|*k!=&n&&k.starts_with(&n)).map(|k|k.components().take(d+1).collect()).collect();if s.is_empty(){return Err(nf())}Ok(s.into_iter().map(|p|Ok(DirEntry(p))).collect::<Vec<_>>().into_iter())}
}
