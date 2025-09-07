
'use strict';

QUnit.module('admin.actions', {
    beforeEach: function() {
        
        
        window._actions_icnt = '100';
        

        const $ = django.jQuery;
        $('#qunit-fixture').append($('#result-table').text());

        Actions(document.querySelectorAll('tr input.action-select'));
    }
});

QUnit.test('check', function(assert) {
    const $ = django.jQuery;
    assert.notOk($('.action-select').is(':checked'));
    $('#action-toggle').click();
    assert.ok($('.action-select').is(':checked'));
});
