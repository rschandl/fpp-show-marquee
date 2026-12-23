(() => {
  "use strict";
  document.addEventListener("DOMContentLoaded", () => {
    const root=document.getElementById("npd");
    if (!root) return;
    const e=id=>document.getElementById("npd"+id);
    const base="/api/plugin/fpp-now-playing-display/";
    let loaded=false;
    const call=async(path,config)=>{
      const opts={cache:"no-store"};
      if (config!==undefined) Object.assign(opts,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(config)});
      const resp=await fetch(base+path,opts);
      if(!resp.ok) throw Error("FPP API returned "+resp.status);
      const data=await resp.json();
      if(data.error) throw Error(data.error);
      return data;
    };
    const notice=(message,bad=false)=>{
      e("Notice").textContent=message;
      e("Notice").className="alert "+(bad?"alert-danger":"alert-success");
    };
    const opt=(el,choices,selected)=>{
      el.replaceChildren();
      for(const item of choices){
        const option=document.createElement("option");
        option.value=item.value;
        option.textContent=item.label;
        el.append(option);
      }
      if(selected&&!choices.some(x=>x.value===selected)){
        const option=document.createElement("option");
        option.value=selected;option.textContent=selected+" (saved)";el.append(option);
      }
      el.value=selected||el.options[0]?.value||"";
    };
    const refreshModels=async(selected)=>{
      const d=await call("models");
      opt(e("Model"),d.models.map(x=>({value:x.name,label:x.name+" ("+x.width+" × "+x.height+")"})),selected);
    };
    const updateControls=()=>{
      e("RemoteWrap").hidden=e("Source").value==="local";
      e("ArtistColor").disabled=e("SameColor").checked;
      e("TitleSize").disabled=e("ArtistSize").disabled=e("AutoSize").checked;
      for (const id of ["BarHeight","Margin","BarColor","TrackColor"]) e(id).disabled=!e("Progress").checked;
    };
    const fill=async(c)=>{
      e("Enabled").checked=c.enabled;
      e("Source").value=c.main_fpp==="http://localhost"?"local":"remote";
      e("Main").value=c.main_fpp==="http://localhost"?"":c.main_fpp;
      e("Poll").value=c.poll_interval;
      e("Layout").value=c.layout;
      e("Color").value=c.color;
      e("ArtistColor").value=c.artist_color||c.color;
      e("SameColor").checked=c.artist_color===null;
      e("AutoSize").checked=c.auto_size;
      e("Condensed").checked=c.allow_condensed_font;
      e("TitleSize").value=c.title_size;
      e("ArtistSize").value=c.artist_size;
      e("Metadata").value=c.metadata_mode;
      e("Order").value=c.filename_order;
      e("Animations").checked=c.show_animations;
      e("Progress").checked=c.progress_enabled;
      e("BarHeight").value=c.progress_height||1;
      e("Margin").value=c.progress_margin;
      e("BarColor").value=c.progress_color;
      e("TrackColor").value=c.progress_track_color;
      e("Idle").value=c.idle_message;
      opt(e("Model"),[],c.model);opt(e("Font"),[],c.font);
      try{await refreshModels(c.model);}catch(err){notice("Could not load models: "+err.message,true);}
      try{const d=await call("fonts");opt(e("Font"),d.fonts.map(x=>({value:x,label:x})),c.font);}catch(err){notice("Could not load fonts: "+err.message,true);}
      updateControls();
      loaded=true;e("Save").disabled=false;
    };
    const read=()=>{
      let host=e("Main").value.trim();
      if(host&&!/^https?:\/\//i.test(host)) host="http://"+host;
      return {
        enabled:e("Enabled").checked,main_fpp:e("Source").value==="local"?"http://localhost":host,
        model:e("Model").value,poll_interval:Number(e("Poll").value),font:e("Font").value,
        layout:e("Layout").value,color:e("Color").value,artist_color:e("SameColor").checked?null:e("ArtistColor").value,
        auto_size:e("AutoSize").checked,allow_condensed_font:e("Condensed").checked,title_size:Number(e("TitleSize").value),artist_size:Number(e("ArtistSize").value),
        metadata_mode:e("Metadata").value,filename_order:e("Order").value,show_animations:e("Animations").checked,
        progress_enabled:e("Progress").checked,progress_height:Number(e("BarHeight").value),progress_margin:Number(e("Margin").value),
        progress_color:e("BarColor").value,progress_track_color:e("TrackColor").value,idle_message:e("Idle").value
      };
    };
    const status=async()=>{
      if(!document.hidden){
        try{
          const d=await call("status");
          e("State").textContent=d.state||"unknown";
          e("State").className="badge "+({playing:"bg-success",idle:"bg-info",disabled:"bg-secondary",offline:"bg-warning text-dark",error:"bg-danger"}[d.state]||"bg-secondary");
          e("StatusText").textContent=(d.message||"")+(d.width?" · "+d.width+" × "+d.height:"")+(d.progress!==null&&d.progress!==undefined?" · "+d.progress+"%":"");
          e("Song").textContent=[d.title,d.artist].filter(Boolean).join(" — ");
          e("Preview").hidden=!d.preview;e("Blank").hidden=!!d.preview;
          if(d.preview) e("Preview").src="data:image/png;base64,"+d.preview;
          else e("Preview").removeAttribute("src");
        }catch(err){
          e("State").textContent="Unavailable";e("State").className="badge bg-danger";
          e("StatusText").textContent=err.message;e("Preview").hidden=true;e("Blank").hidden=false;
        }
      }
      setTimeout(status,2000);
    };
    for(const id of ["Source","SameColor","AutoSize","Progress"]) e(id).addEventListener("change",updateControls);
    e("ReloadModels").addEventListener("click",async()=>{try{await refreshModels(e("Model").value);}catch(err){notice(err.message,true);}});
    e("Check").addEventListener("click",async()=>{
      if(!loaded)return;
      e("Check").disabled=true;
      try{const r=await call("check",read());notice(r.message);}catch(err){notice(err.message,true);}finally{e("Check").disabled=false;}
    });
    e("Form").addEventListener("submit",async ev=>{
      ev.preventDefault();
      if(!loaded)return;
      e("Save").disabled=true;e("SaveState").textContent="Saving…";
      try{await call("config",read());notice("Settings saved. Output updates on the next poll.");e("SaveState").textContent="Saved";}
      catch(err){notice(err.message,true);e("SaveState").textContent="Not saved";}
      finally{e("Save").disabled=false;}
    });
    call("config").then(d=>fill(d.config)).catch(err=>notice(err.message,true));
    status();
  });
})();
