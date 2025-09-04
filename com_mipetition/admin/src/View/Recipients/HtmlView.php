<?php
/**
 * @package     Joomla.Administrator
 * @subpackage  com_mipetition
 */

namespace Joomla\Component\Mipetition\Administrator\View\Recipients;

\defined('_JEXEC') or die;

use Joomla\CMS\MVC\View\HtmlView as BaseHtmlView;
use Joomla\CMS\Toolbar\ToolbarHelper;
use Joomla\CMS\Language\Text;

/**
 * View class for listing recipients.
 */
class HtmlView extends BaseHtmlView
{
    protected $items;

    public function display($tpl = null)
    {
        $this->items = $this->get('Items');

        ToolbarHelper::title(Text::_('COM_MIPETITION_RECIPIENTS_TITLE'), 'envelope');
        ToolbarHelper::addNew('recipient.add');

        parent::display($tpl);
    }
}
