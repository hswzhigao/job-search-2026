import {Compartment, EditorState, StateEffect, StateField} from '@codemirror/state';
import {Decoration, EditorView, WidgetType, keymap, placeholder} from '@codemirror/view';
import {defaultKeymap, history, historyKeymap, isolateHistory} from '@codemirror/commands';

// Keep the existing text format on disk. Show each reference as a single editable unit.
const refresh = StateEffect.define();
class Picture extends WidgetType {
  constructor(id, render, owner) {
    super();
    this.id=id;
    this.render=render;
    this.owner=owner;
  }
  eq(other){return this.id===other.id && this.owner===other.owner;}
  toDOM(view){
    const node=this.render(this.id);
    node.addEventListener('load',()=>view.requestMeasure(),true);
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
      const widget=new Picture(match[1],renderImage,imageVersion);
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
      keymap.of([{key:'Tab',run(view){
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
