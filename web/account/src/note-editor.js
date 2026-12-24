import {Compartment, EditorSelection, EditorState, StateEffect, StateField} from '@codemirror/state';
import {Decoration, EditorView, WidgetType, keymap, placeholder} from '@codemirror/view';
import {defaultKeymap, history, historyKeymap, isolateHistory} from '@codemirror/commands';

// Keep the existing text format on disk. Show each reference as a single editable unit.
const refresh = StateEffect.define();
class Picture extends WidgetType {
  constructor(id, render, owner, bind) {
    super();
    this.bind=bind;
    this.id=id;
    this.render=render;
    this.owner=owner;
  }
  eq(other){return this.id===other.id && this.owner===other.owner;}
  toDOM(view){
    const node=this.render(this.id);
    node.addEventListener('load',()=>view.requestMeasure(),true);
    this.bind(view,node);
    return node;
  }
}

export function createEditor(host, onEdit, toast){
  const writable=new Compartment();
  const maxLength=200000;
  let noteId, position, renderImage, pattern, imageVersion=0;
  function pictures(text){
    const ranges=[];
    if(pattern) for(const match of text.toString().matchAll(pattern)){
      const widget=new Picture(match[1],renderImage,imageVersion,draggable);
      ranges.push(Decoration.replace({widget}).range(match.index,match.index+match[0].length));
    }
    return Decoration.set(ranges);
  }
  const images=StateField.define({
    create:state=>pictures(state.doc),
    update:(value,tr)=>tr.docChanged || tr.effects.some(e=>e.is(refresh)) ? pictures(tr.newDoc) : value,
    provide:field=>[
      EditorView.decorations.from(field),
      EditorView.atomicRanges.of(view=>view.state.field(field))
    ]
  });
  // Keep each image occurrence independent, even when the same file is inserted twice.
  function adjacent(view, pos){
    let found;
    view.state.field(images).between(pos,pos,(from,to)=>{
      if(!found || to===pos) found={from,to};
    });
    return found;
  }
  function move(view,range,target){
    const {from,to}=range;
    if(view.state.readOnly || target==null || target>=from && target<=to) return;
    const other=adjacent(view,target);
    if(other && target>other.from && target<other.to) {
      target=target<from ? other.from : other.to;
    }
    const marker=view.state.sliceDoc(from,to);
    view.dispatch({
      changes:[{from,to},{from:target,insert:marker}],
      selection:{anchor:target<from ? target+marker.length : target},
      annotations:isolateHistory.of('full'),userEvent:'move.picture',scrollIntoView:true
    });
    // Save the drop caret for redo. Mapping the pre-drag cursor through a
    // delete + insert would otherwise leave it at the previous location.
    view.dispatch({selection:view.state.selection});
    view.focus();
  }
  const arrows=['Left','Right','Up','Down'].map((direction,index)=>({
    key:'Alt-Arrow'+direction,
    run(view){
      const selection=view.state.selection.main;
      if(view.state.readOnly || !selection.empty) return false;
      const range=adjacent(view,selection.head);
      if(!range) return false;
      const forward=index%2===1;
      const start=EditorSelection.cursor(forward?range.to:range.from);
      const next=index<2?view.moveByChar(start,forward):view.moveVertically(start,forward);
      move(view,range,next.head);
      return true;
    }
  }));

  function draggable(view,node){
    if(!node.classList.contains('note-picture')) return;
    let drag, suppressClick=false;
    node.title='点击放大 · 拖动调整位置 · 光标紧邻图片时按 Alt / Option + 方向键';
    node.addEventListener('click',event=>{
      if(suppressClick && event.detail){
        event.preventDefault();
        event.stopImmediatePropagation();
      }
      suppressClick=false;
    },true);
    node.onpointerdown=event=>{
      suppressClick=false;
      if(!event.isPrimary || event.button!==0 || view.state.readOnly) return;
      const from=view.posAtDOM(node);
      let range;
      view.state.field(images).between(from,from,(a,b)=>{if(a===from) range={from:a,to:b};});
      if(!range) return;
      drag={range,doc:view.state.doc,x:event.clientX,y:event.clientY};
      node.setPointerCapture(event.pointerId);
    };
    node.onpointermove=event=>{
      if(!drag || !event.isPrimary) return;
      const {clientX:x,clientY:y}=event;
      if(!drag.caret && Math.hypot(x-drag.x,y-drag.y)<5) return;
      if(!drag.caret){
        suppressClick=true;
        node.classList.add('moving');
        drag.caret=document.createElement('span');
        drag.caret.className='picture-drop';
        view.dom.append(drag.caret);
      }
      const box=view.scrollDOM.getBoundingClientRect();
      if(y<box.top+20) view.scrollDOM.scrollTop-=20;
      if(y>box.bottom-20) view.scrollDOM.scrollTop+=20;
      const inside=x>=box.left && x<=box.right && y>=box.top && y<=box.bottom;
      drag.target=inside ? view.posAtCoords({x,y}) : null;
      const rect=drag.target==null ? null : view.coordsAtPos(drag.target);
      drag.caret.hidden=!rect;
      if(rect) Object.assign(drag.caret.style,{
        left:rect.left+'px',top:rect.top+'px',height:Math.max(18,rect.height)+'px'
      });
    };
    function release(){
      drag?.caret?.remove();
      node.classList.remove('moving');
      drag=null;
    }
    node.onpointerup=event=>{
      if(!drag || !event.isPrimary) return;
      const last=drag;
      release();
      if(last.caret && last.doc===view.state.doc) move(view,last.range,last.target);
    };
    node.onlostpointercapture=node.onpointercancel=release;
  }
  const access=locked=>[EditorState.readOnly.of(locked),EditorView.editable.of(!locked)];
  function state(doc,locked){
    return EditorState.create({doc,extensions:[
      images,history(),writable.of(access(locked)),EditorView.lineWrapping,
      EditorView.contentAttributes.of({'aria-label':'笔记正文','aria-multiline':'true',spellcheck:'false'}),
      placeholder('用自己的话记录，或直接粘贴截图…'),
      // Removing a picture and typing beside it are separate undo steps.
      EditorState.transactionExtender.of(tr=>{
        if(!tr.docChanged) return null;
        let isolate=tr.isUserEvent('input.paste');
        tr.changes.iterChangedRanges((from,to)=>{
          if(to>from && tr.startState.sliceDoc(from,to).includes('](attachment:')) isolate=true;
        });
        return isolate ? {annotations:isolateHistory.of('full')} : null;
      }),
      EditorState.transactionFilter.of(tr=>{
        if(!tr.docChanged || tr.newDoc.length<=maxLength || tr.newDoc.length<tr.startState.doc.length) return tr;
        toast('正文最多 20 万字，请分段保存。');
        return [];
      }),
      keymap.of([...arrows,{key:'Tab',run(view){
        if(view.state.readOnly) return false;
        view.dispatch(view.state.replaceSelection('  '));
        return true;
      }},...historyKeymap,...defaultKeymap]),
      EditorView.updateListener.of(update=>{
        if(!update.docChanged) return;
        if(position){
          // Text typed during upload stays after the pasted picture.
          const {start,end}=position;
          if(start!==end && update.changes.touchesRange(start,end)) position=null;
          else {
            position.start=update.changes.mapPos(start,-1);
            position.end=update.changes.mapPos(end,-1);
          }
        }
        onEdit();
      })
    ]});
  }
  const view=new EditorView({parent:host,state:state('',false)});
  return {
    maxLength,
    get value(){return view.state.doc.toString();},
    get selectionStart(){return view.state.selection.main.from;},
    get selectionEnd(){return view.state.selection.main.to;},
    get readOnly(){return view.state.readOnly;},
    set readOnly(locked){
      if(locked!==view.state.readOnly) view.dispatch({effects:writable.reconfigure(access(locked))});
    },
    load(note){
      if(noteId===note?.id && this.value===(note?.body||'')) return;
      noteId=note?.id;
      position=null;
      // Reset history between notes, so undo cannot restore another note's text.
      view.setState(state(note?.body||'',!!note?.deleted));
    },
    displayImages(regex,render){
      pattern=regex;
      renderImage=render;
      imageVersion++;
      view.dispatch({effects:refresh.of(null)});
    },
    mark(){
      position={start:this.selectionStart,end:this.selectionEnd};
      return position;
    },
    release(mark){
      if(position!==mark) return false;
      position=null;
      return true;
    },
    replace(text,start,end,keepCursor=false){
      if(this.readOnly) return;
      view.dispatch({changes:{from:start,to:end,insert:text},
        ...(keepCursor ? {} : {selection:{anchor:start+view.state.toText(text).length},scrollIntoView:true}),
        userEvent:'input.paste'});
    },
    focus(){view.focus();},
    select(){view.dispatch({selection:{anchor:0,head:view.state.doc.length}});},
    onPaste(handler){view.contentDOM.addEventListener('paste',handler,true);}
  };
}
