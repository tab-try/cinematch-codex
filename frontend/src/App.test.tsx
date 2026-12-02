import {afterEach,beforeEach,describe,expect,it,vi} from 'vitest'
import {cleanup,render,screen,waitFor,fireEvent} from '@testing-library/react'
import {MemoryRouter} from 'react-router-dom'
import App from './App'

const movie={id:900001,title:'The Last Signal',overview:'A signal from space.',genres:['Science Fiction'],keywords:['space'],cast:[],director:null,release_date:'',rating:null,vote_count:null,popularity:null,runtime:null,language:null,poster_path:null,backdrop_path:null}
afterEach(()=>cleanup())
let saved=false
beforeEach(()=>{saved=false;vi.stubGlobal('fetch',vi.fn(async(input:string,init?:RequestInit)=>{const path=String(input);let body:unknown={};if(path.includes('/status'))body={source:'Fictional demo',demo_mode:true,raw_count:12,usable_count:12,genre_count:8,feature_count:323};else if(path.includes('/genres'))body=['Science Fiction'];else if(path.includes('/watchlist/recommendations'))body=[];else if(path.includes('/watchlist/900001')){saved=init?.method==='PUT';body={saved}}else if(path.includes('/watchlist'))body=saved?[movie]:[];else if(path.includes('/movies/900001/recommendations'))body=[];else if(path.includes('/movies/900001'))body=movie;else if(path.includes('/movies'))body={items:[movie],total:1,page:1,pages:1};return {ok:true,json:async()=>body} as Response}))})

describe('core journeys',()=>{
  it('renders catalog cards and working navigation',async()=>{render(<MemoryRouter><App/></MemoryRouter>);expect(await screen.findByText('Movies worth exploring')).toBeTruthy();expect(screen.getAllByText('The Last Signal').length).toBeGreaterThan(0);expect(screen.getByRole('link',{name:'Explore'}).getAttribute('href')).toBe('/explore')})
  it('searches titles and opens a movie',async()=>{render(<MemoryRouter initialEntries={['/explore']}><App/></MemoryRouter>);const input=screen.getByPlaceholderText('Search movie titles');fireEvent.change(input,{target:{value:'Signal'}});await waitFor(()=>expect((fetch as ReturnType<typeof vi.fn>).mock.calls.some(([url])=>String(url).includes('query=Signal'))).toBe(true));expect(await screen.findByText('1 movie')).toBeTruthy();expect((await screen.findByRole('link',{name:'View The Last Signal'})).getAttribute('href')).toBe('/movie/900001')})
  it('saves a movie through the API',async()=>{render(<MemoryRouter initialEntries={['/movie/900001']}><App/></MemoryRouter>);fireEvent.click(await screen.findByRole('button',{name:'Add to watchlist'}));await waitFor(()=>expect(saved).toBe(true));expect(await screen.findByRole('button',{name:'Saved to watchlist'})).toBeTruthy()})
  it('shows the empty watchlist state',async()=>{render(<MemoryRouter initialEntries={['/watchlist']}><App/></MemoryRouter>);expect(await screen.findByText('Your watchlist is empty.')).toBeTruthy();expect(screen.getAllByRole('link',{name:/Explore movies/})[0].getAttribute('href')).toBe('/explore')})
})




