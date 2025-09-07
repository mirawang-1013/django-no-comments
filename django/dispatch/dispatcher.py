import asyncio

import logging

import threading

import weakref



from asgiref.sync import async_to_sync, iscoroutinefunction, sync_to_async



from django.utils.inspect import func_accepts_kwargs



logger = logging.getLogger("django.dispatch")





def _make_id(target):

    if hasattr(target, "__func__"):

        return (id(target.__self__), id(target.__func__))

    return id(target)





NONE_ID = _make_id(None)



                      

NO_RECEIVERS = object()





class Signal:

    



    def __init__(self, use_caching=False):

        

        self.receivers = []

        self.lock = threading.Lock()

        self.use_caching = use_caching

                                                                           

                                                                        

                                                                   

                                                                           

                                                          

        self.sender_receivers_cache = weakref.WeakKeyDictionary() if use_caching else {}

        self._dead_receivers = False



    def connect(self, receiver, sender=None, weak=True, dispatch_uid=None):

        

        from django.conf import settings



                                                           

        if settings.configured and settings.DEBUG:

            if not callable(receiver):

                raise TypeError("Signal receivers must be callable.")

                                

            if not func_accepts_kwargs(receiver):

                raise ValueError(

                    "Signal receivers must accept keyword arguments (**kwargs)."

                )



        if dispatch_uid:

            lookup_key = (dispatch_uid, _make_id(sender))

        else:

            lookup_key = (_make_id(receiver), _make_id(sender))



        is_async = iscoroutinefunction(receiver)



        if weak:

            ref = weakref.ref

            receiver_object = receiver

                                     

            if hasattr(receiver, "__self__") and hasattr(receiver, "__func__"):

                ref = weakref.WeakMethod

                receiver_object = receiver.__self__

            receiver = ref(receiver)

            weakref.finalize(receiver_object, self._flag_dead_receivers)



                                                                             

                                                                            

                                                                         

                    

        sender_ref = None

        if sender is not None:

            try:

                sender_ref = weakref.ref(sender, self._flag_dead_receivers)

            except TypeError:

                pass



        with self.lock:

            self._clear_dead_receivers()

            if not any(r_key == lookup_key for r_key, _, _, _ in self.receivers):

                self.receivers.append((lookup_key, receiver, sender_ref, is_async))

            self.sender_receivers_cache.clear()



    def disconnect(self, receiver=None, sender=None, dispatch_uid=None):

        

        if dispatch_uid:

            lookup_key = (dispatch_uid, _make_id(sender))

        else:

            lookup_key = (_make_id(receiver), _make_id(sender))



        disconnected = False

        with self.lock:

            self._clear_dead_receivers()

            for index in range(len(self.receivers)):

                r_key, *_ = self.receivers[index]

                if r_key == lookup_key:

                    disconnected = True

                    del self.receivers[index]

                    break

            self.sender_receivers_cache.clear()

        return disconnected



    def has_listeners(self, sender=None):

        sync_receivers, async_receivers = self._live_receivers(sender)

        return bool(sync_receivers) or bool(async_receivers)



    def send(self, sender, **named):

        

        if (

            not self.receivers

            or self.sender_receivers_cache.get(sender) is NO_RECEIVERS

        ):

            return []

        responses = []

        sync_receivers, async_receivers = self._live_receivers(sender)

        for receiver in sync_receivers:

            response = receiver(signal=self, sender=sender, **named)

            responses.append((receiver, response))

        if async_receivers:



            async def asend():

                async_responses = await asyncio.gather(

                    *(

                        receiver(signal=self, sender=sender, **named)

                        for receiver in async_receivers

                    )

                )

                return zip(async_receivers, async_responses)



            responses.extend(async_to_sync(asend)())

        return responses



    async def asend(self, sender, **named):

        

        if (

            not self.receivers

            or self.sender_receivers_cache.get(sender) is NO_RECEIVERS

        ):

            return []

        sync_receivers, async_receivers = self._live_receivers(sender)

        if sync_receivers:



            @sync_to_async

            def sync_send():

                responses = []

                for receiver in sync_receivers:

                    response = receiver(signal=self, sender=sender, **named)

                    responses.append((receiver, response))

                return responses



        else:



            async def sync_send():

                return []



        responses, async_responses = await asyncio.gather(

            sync_send(),

            asyncio.gather(

                *(

                    receiver(signal=self, sender=sender, **named)

                    for receiver in async_receivers

                )

            ),

        )

        responses.extend(zip(async_receivers, async_responses))

        return responses



    def _log_robust_failure(self, receiver, err):

        logger.error(

            "Error calling %s in Signal.send_robust() (%s)",

            receiver.__qualname__,

            err,

            exc_info=err,

        )



    def send_robust(self, sender, **named):

        

        if (

            not self.receivers

            or self.sender_receivers_cache.get(sender) is NO_RECEIVERS

        ):

            return []



                                                                   

                                                                    

        responses = []

        sync_receivers, async_receivers = self._live_receivers(sender)

        for receiver in sync_receivers:

            try:

                response = receiver(signal=self, sender=sender, **named)

            except Exception as err:

                self._log_robust_failure(receiver, err)

                responses.append((receiver, err))

            else:

                responses.append((receiver, response))

        if async_receivers:



            async def asend_and_wrap_exception(receiver):

                try:

                    response = await receiver(signal=self, sender=sender, **named)

                except Exception as err:

                    self._log_robust_failure(receiver, err)

                    return err

                return response



            async def asend():

                async_responses = await asyncio.gather(

                    *(

                        asend_and_wrap_exception(receiver)

                        for receiver in async_receivers

                    )

                )

                return zip(async_receivers, async_responses)



            responses.extend(async_to_sync(asend)())

        return responses



    async def asend_robust(self, sender, **named):

        

        if (

            not self.receivers

            or self.sender_receivers_cache.get(sender) is NO_RECEIVERS

        ):

            return []



                                                                   

                                                                    

        sync_receivers, async_receivers = self._live_receivers(sender)



        if sync_receivers:



            @sync_to_async

            def sync_send():

                responses = []

                for receiver in sync_receivers:

                    try:

                        response = receiver(signal=self, sender=sender, **named)

                    except Exception as err:

                        self._log_robust_failure(receiver, err)

                        responses.append((receiver, err))

                    else:

                        responses.append((receiver, response))

                return responses



        else:



            async def sync_send():

                return []



        async def asend_and_wrap_exception(receiver):

            try:

                response = await receiver(signal=self, sender=sender, **named)

            except Exception as err:

                self._log_robust_failure(receiver, err)

                return err

            return response



        responses, async_responses = await asyncio.gather(

            sync_send(),

            asyncio.gather(

                *(asend_and_wrap_exception(receiver) for receiver in async_receivers),

            ),

        )

        responses.extend(zip(async_receivers, async_responses))

        return responses



    def _clear_dead_receivers(self):

                                                    

        if self._dead_receivers:

            self._dead_receivers = False

            self.receivers = [

                r

                for r in self.receivers

                if (

                    not (isinstance(r[1], weakref.ReferenceType) and r[1]() is None)

                    and not (r[2] is not None and r[2]() is None)

                )

            ]



    def _live_receivers(self, sender):

        

        receivers = None

        if self.use_caching and not self._dead_receivers:

            receivers = self.sender_receivers_cache.get(sender)

                                                                             

                                                                       

                                      

            if receivers is NO_RECEIVERS:

                return [], []

        if receivers is None:

            with self.lock:

                self._clear_dead_receivers()

                senderkey = _make_id(sender)

                receivers = []

                for (

                    (_receiverkey, r_senderkey),

                    receiver,

                    sender_ref,

                    is_async,

                ) in self.receivers:

                    if r_senderkey == NONE_ID or r_senderkey == senderkey:

                        receivers.append((receiver, sender_ref, is_async))

                if self.use_caching:

                    if not receivers:

                        self.sender_receivers_cache[sender] = NO_RECEIVERS

                    else:

                                                                   

                        self.sender_receivers_cache[sender] = receivers

        non_weak_sync_receivers = []

        non_weak_async_receivers = []

        for receiver, sender_ref, is_async in receivers:

                                                           

            if isinstance(receiver, weakref.ReferenceType):

                receiver = receiver()

                if receiver is None:

                    continue

            if sender_ref is not None and sender_ref() is None:

                continue

            if is_async:

                non_weak_async_receivers.append(receiver)

            else:

                non_weak_sync_receivers.append(receiver)

        return non_weak_sync_receivers, non_weak_async_receivers



    def _flag_dead_receivers(self, reference=None):

                                                                             

                                                                         

                                                                          

                                                                               

                                                                             

                    

        self._dead_receivers = True





def receiver(signal, **kwargs):

    



    def _decorator(func):

        if isinstance(signal, (list, tuple)):

            for s in signal:

                s.connect(func, **kwargs)

        else:

            signal.connect(func, **kwargs)

        return func



    return _decorator

